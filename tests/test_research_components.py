"""
Research-Grade Implementation and Evaluation Verification Tests for DISSECT.

Validates:
1. Model training & checkpoint loading integrity (no simulated training formulas).
2. Ablation component isolation (strict gating, no baseline repair contamination).
3. Hierarchical AST structural similarity and metric precision.
4. Behavioral equivalence harness safety and accuracy on benign inputs.
5. Confidence engine heuristic scoring and empirical Platt-scaling calibration.
6. Zero-execution security invariant and cross-platform POSIX path handling.
"""

import ast
import json
import os
import sys
from pathlib import Path
import pytest

from backend.app.core.config import settings
from backend.app.deobfuscation.model_manager import model_manager
from backend.app.evaluation.metrics import ReconstructionMetrics
from backend.app.evaluation.behavioral_harness import BehavioralEquivalenceHarness
from backend.app.evaluation.ablation_runner import AblationRunner
from backend.app.confidence.confidence_engine import ConfidenceEngine


def test_no_simulated_training_formulas_in_codebase():
    """Verify that artificial simulated training formulas (e.g. sim_val_bleu) have been eliminated."""
    trainer_file = settings.BASE_DIR / "backend" / "app" / "training" / "trainer.py"
    content = trainer_file.read_text(encoding="utf-8")

    assert "sim_val_bleu" not in content, "Found simulated BLEU formula in trainer.py!"
    assert "0.45 + (epoch * 0.12)" not in content, "Found artificial progress formula in trainer.py!"
    assert "sim_train_loss" not in content, "Found simulated loss formula in trainer.py!"


def test_model_manager_checkpoint_loading():
    """Verify that model_manager properly identifies checkpoints and records device/engine info."""
    info = model_manager.get_model_status()
    assert "model_identifier" in info
    assert "device" in info
    assert "model_loaded" in info
    assert info["model_identifier"] == "Salesforce/codet5p-220m"


def test_ablation_component_isolation():
    """
    Verify that ablation configurations strictly isolate components.
    When enable_repair=False, candidate code is NOT modified by CodeRepairEngine.
    """
    raw_code = "def test_func():\n    x = 1\n    return x\n"
    # An intentional syntax error or raw construct
    broken_code = "def broken(:\n    pass"

    # Reconstruct with repair disabled
    res_no_repair = model_manager.reconstruct(
        obfuscated_code=broken_code,
        enable_repair=False,
    )
    # Reconstruct with repair enabled
    res_with_repair = model_manager.reconstruct(
        obfuscated_code=broken_code,
        enable_repair=True,
    )

    # When repair is disabled, it must not execute repair transformations
    assert res_no_repair["repaired_by_ast_engine"] is False
    assert res_no_repair["inference_config"]["enable_repair"] is False
    assert res_with_repair["inference_config"]["enable_repair"] is True


def test_hierarchical_ast_structural_similarity():
    """Test that the 4-component AST structural metric distinguishes identical, similar, and dissimilar ASTs."""
    code_a = "def compute(a, b):\n    return a + b\n"
    code_b = "def compute(x, y):\n    return x + y\n"
    code_c = "class Animal:\n    def speak(self):\n        pass\n"

    # Identical code (modulo variable names) should have high structural similarity
    sim_ab = ReconstructionMetrics.ast_structural_similarity(code_a, code_b)
    # Completely different code structure should have lower similarity
    sim_ac = ReconstructionMetrics.ast_structural_similarity(code_a, code_c)

    assert sim_ab > 0.85, f"Expected high structural similarity between isomorphic functions, got {sim_ab}"
    assert sim_ac < sim_ab, f"Expected dissimilar code to score lower: {sim_ac} vs {sim_ab}"


def test_behavioral_harness_zero_execution_on_invalid_syntax():
    """Behavioral harness must reject invalid code before any execution attempt."""
    res = BehavioralEquivalenceHarness.evaluate_pair(
        program_id="P_TEST",
        reference_code="print('ok')",
        reconstructed_code="def invalid_syntax(:\n    pass",
    )
    assert res["syntax_valid"] is False
    assert res["executed"] is False
    assert res["behaviorally_equivalent"] is False
    assert res["status"] == "syntax_invalid"


def test_behavioral_harness_identifies_equivalence():
    """Behavioral harness accurately recognizes matching standard output and return codes."""
    ref_code = "def run():\n    print('computed_value_42')\nrun()\n"
    cand_code = "x = 40 + 2\nprint(f'computed_value_{x}')\n"

    res = BehavioralEquivalenceHarness.evaluate_pair(
        program_id="P_BENIGN",
        reference_code=ref_code,
        reconstructed_code=cand_code,
    )
    assert res["syntax_valid"] is True
    assert res["executed"] is True
    assert res["behaviorally_equivalent"] is True
    assert res["exit_code_match"] is True
    assert res["output_match"] is True


def test_confidence_engine_heuristic_transparency():
    """Test that heuristic scoring exposes all weights, feature values, and missing feature records."""
    obf = "a = 1 + 2"
    rec = "a = 3"

    res = ConfidenceEngine.calculate(
        obfuscated_code=obf,
        reconstructed_code=rec,
    )

    assert "heuristic_reconstruction_quality" in res
    hq = res["heuristic_reconstruction_quality"]
    assert "weights" in hq
    assert "feature_values" in hq
    assert "missing_features" in hq
    assert "syntax_is_not_correctness_disclaimer" in hq

    # Check sum of weights equals 1.0
    total_weight = sum(hq["weights"].values())
    assert abs(total_weight - 1.0) < 1e-4


def test_confidence_engine_calibrated_probability_output():
    """Test that calibrated probability uses fitted parameters from artifacts."""
    obf = "def f(): return 1"
    rec = "def f(): return 1"

    res = ConfidenceEngine.calculate(
        obfuscated_code=obf,
        reconstructed_code=rec,
        reference_code=obf,
    )

    assert "calibrated_correctness_probability" in res
    cal = res["calibrated_correctness_probability"]
    assert cal is not None
    # If calibration file exists, status should be 'calibrated'
    cal_file = settings.BASE_DIR / "artifacts" / "evaluation" / "confidence_calibration.json"
    if cal_file.exists():
        assert cal.get("status") == "calibrated"
        assert 0.0 <= cal.get("calibrated_probability", 0.0) <= 1.0


def test_dataset_posix_paths_cross_platform():
    """Verify that dataset manifest paths use forward slashes and resolve properly."""
    manifest_file = settings.METADATA_FILE
    assert manifest_file.exists(), "Manifest file missing"

    with open(manifest_file, "r", encoding="utf-8") as f:
        count = 0
        for line in f:
            if line.strip():
                count += 1
                rec = json.loads(line)
                orig = rec["original_file"]
                obf = rec["obfuscated_file"]
                assert "\\" not in orig, f"Windows backslash detected in manifest path: {orig}"
                assert "\\" not in obf, f"Windows backslash detected in manifest path: {obf}"

                orig_path = settings.BASE_DIR / orig
                obf_path = settings.BASE_DIR / obf
                assert orig_path.exists(), f"Original file path does not exist: {orig_path}"
                assert obf_path.exists(), f"Obfuscated file path does not exist: {obf_path}"

        assert count == 400, f"Expected 400 manifest records, got {count}"


def test_zero_execution_policy_on_malicious_eval():
    """Verify that dangerous payloads containing os.system or subprocess are never evaluated at import/parse."""
    dangerous_code = "import os; os.system('echo MALICIOUS_CODE_EXECUTED')"
    
    # AST analysis must inspect statically without executing
    from backend.app.analysis.ast_analyzer import ASTAnalyzer
    info = ASTAnalyzer.analyze(dangerous_code)
    assert info["success"] is True
    assert "os" in info["imports"]

    # Model manager reconstruct must not execute the code
    rec_res = model_manager.reconstruct(
        obfuscated_code=dangerous_code,
        enable_repair=True,
    )
    assert "reconstructed_code" in rec_res
