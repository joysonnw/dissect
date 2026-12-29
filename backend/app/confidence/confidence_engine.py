"""
Multi-factor confidence scoring and calibration engine for DISSECT.

Strictly differentiates between:
1. Transparent Heuristic Reconstruction-Quality Score:
   - Clearly documents every feature, weight, and formula.
   - Explicitly records missing information.
   - Does NOT treat syntax validity as proof of correctness.
   - Avoids inflated baseline scores and avoids double-counting correlated evidence.
   - Exposes raw evidence for academic and analyst inspection.

2. Empirically Calibrated Probability of Correctness:
   - Only calculated when empirical calibration parameters fitted on the validation set
     (P071 - P085) are available.
   - Evaluated on the held-out test partition (P086 - P100) using Brier score and ECE.
   - Expresses empirical probability of semantic equivalence under the evaluation test suite.
   - Explicitly notes that finite test equivalence does not prove universal correctness.
"""

import ast
import json
import math
from pathlib import Path
from typing import Dict, Any, Optional, List
from collections import Counter

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger
from backend.app.evaluation.metrics import ReconstructionMetrics

logger = get_logger("confidence_engine")


class ConfidenceEngine:
    """Computes transparent heuristic reconstruction-quality scores and empirical calibrated confidence."""

    _calibration_params: Optional[Dict[str, Any]] = None

    @classmethod
    def load_calibration_parameters(cls, path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
        """Loads fitted calibration parameters from disk if available."""
        target_path = path or (settings.BASE_DIR / "artifacts" / "evaluation" / "confidence_calibration.json")
        if target_path.exists():
            try:
                with open(target_path, "r", encoding="utf-8") as f:
                    cls._calibration_params = json.load(f)
                return cls._calibration_params
            except Exception as e:
                logger.warning(f"Could not load calibration parameters from {target_path}: {e}")
                cls._calibration_params = None
        return None

    @classmethod
    def calculate(
        cls,
        obfuscated_code: str,
        reconstructed_code: str,
        reconstructed_ast: Optional[Dict[str, Any]] = None,
        reconstructed_cfg: Optional[Dict[str, Any]] = None,
        reference_code: Optional[str] = None,
        reference_ast: Optional[Dict[str, Any]] = None,
        reference_cfg: Optional[Dict[str, Any]] = None,
        tier_reports: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Calculates reconstruction confidence. Automatically toggles between
        Blind Mode and Reference Mode based on whether reference_code is supplied.
        """
        has_reference = bool(reference_code and reference_code.strip())

        # Factor 1: Syntax Validity (Prerequisite, NOT proof of correctness)
        syntax_valid, syntax_err = ReconstructionMetrics.syntax_validity(reconstructed_code)
        syntax_status = "Syntactically valid Python" if syntax_valid else f"Syntax error: {syntax_err}"

        # Compute 4-tier breakdown
        tiers = cls._compute_tier_scores(
            obfuscated_code=obfuscated_code,
            reconstructed_code=reconstructed_code,
            syntax_valid=1.0 if syntax_valid else 0.0,
            tier_reports=tier_reports,
            reconstructed_ast=reconstructed_ast,
        )

        if not has_reference:
            res = cls._calculate_blind_heuristic(
                obfuscated_code=obfuscated_code,
                reconstructed_code=reconstructed_code,
                syntax_valid=1.0 if syntax_valid else 0.0,
                syntax_status=syntax_status,
                reconstructed_ast=reconstructed_ast,
                reconstructed_cfg=reconstructed_cfg,
                tiers=tiers,
            )
        else:
            res = cls._calculate_reference_heuristic(
                obfuscated_code=obfuscated_code,
                reconstructed_code=reconstructed_code,
                reference_code=reference_code,
                syntax_valid=1.0 if syntax_valid else 0.0,
                syntax_status=syntax_status,
                reconstructed_ast=reconstructed_ast,
                reconstructed_cfg=reconstructed_cfg,
                reference_ast=reference_ast,
                reference_cfg=reference_cfg,
                tiers=tiers,
            )

        # Attempt empirical calibration
        res["calibrated_correctness_probability"] = cls._apply_calibration(res, has_reference)
        res["deobfuscation_tiers"] = tiers
        return res

    @classmethod
    def _compute_tier_scores(
        cls,
        obfuscated_code: str,
        reconstructed_code: str,
        syntax_valid: float,
        tier_reports: Optional[Dict[str, Any]],
        reconstructed_ast: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Computes evidence-backed scores and statuses for each of the 4 deobfuscation tiers."""
        reports = tier_reports or {}
        t1 = reports.get("tier1_encoding_recovery", {})
        t2 = reports.get("tier2_syntactic_deobfuscation", {})
        t3 = reports.get("tier3_structural_reconstruction", {})
        t4 = reports.get("tier4_semantic_reconstruction", {})

        # Tier 1: Encoding Recovery
        payloads_count = t1.get("payloads_extracted_count", 0)
        has_embedded = t1.get("embedded_source_recovered", False)
        if has_embedded:
            t1_score = 1.0
            t1_status = f"Extracted {payloads_count} payload(s) with embedded source code recovered"
        elif payloads_count > 0:
            t1_score = 0.85
            t1_status = f"Decoded {payloads_count} literal payload(s)"
        else:
            t1_score = 0.70
            t1_status = "No dynamic encodings detected (clean literal structure)"

        # Tier 2: Syntactic Deobfuscation
        folded = t2.get("constants_folded_count", 0)
        dead_removed = t2.get("dead_branches_removed_count", 0)
        if not syntax_valid:
            t2_score = 0.0
            t2_status = "Syntax invalid - syntactic deobfuscation failed"
        elif folded > 0 or dead_removed > 0:
            t2_score = 1.0
            t2_status = f"Syntax valid; {folded} constant(s) folded, {dead_removed} dead branch(es) eliminated"
        else:
            t2_score = 0.80
            t2_status = "Syntax valid; no dead code or constant simplifications required"

        # Tier 3: Structural Reconstruction
        wrappers_removed = t3.get("dynamic_wrappers_removed_count", 0)
        asts_merged = t3.get("secondary_asts_merged_count", 0)
        lambdas_unwrapped = t3.get("lambdas_unwrapped_count", 0)
        still_has_exec = "exec(" in reconstructed_code or "eval(" in reconstructed_code

        if wrappers_removed > 0 or asts_merged > 0:
            t3_score = 0.95
            t3_status = f"Successfully unwrapped {wrappers_removed} dynamic wrapper(s) and merged {asts_merged} secondary AST(s)"
        elif still_has_exec:
            t3_score = 0.40
            t3_status = "Code still contains dynamic execution construct (unwrapped partially)"
        else:
            t3_score = 0.85
            t3_status = "Standard structural topology preserved"

        # Tier 4: Semantic Reconstruction
        rec_funcs = t4.get("recovered_functions", [])
        norm_vars = t4.get("normalized_identifiers_count", 0)
        if rec_funcs:
            t4_score = 0.90
            t4_status = f"Recovered {len(rec_funcs)} function(s) [{', '.join(rec_funcs)}] and {norm_vars} identifier(s)"
        elif norm_vars > 0:
            t4_score = 0.75
            t4_status = f"Normalized {norm_vars} obfuscated identifier(s)"
        else:
            t4_score = 0.65
            t4_status = "No semantic identifiers normalized"

        return {
            "tier1_encoding_recovery": {
                "name": "Encoding Recovery",
                "score": round(t1_score, 2),
                "status": t1_status,
                "payloads_extracted": payloads_count,
                "encoding_techniques": t1.get("encoding_techniques", []),
                "embedded_source_found": has_embedded,
                "payloads_details": t1.get("extracted_payloads", []),
            },
            "tier2_syntactic_deobfuscation": {
                "name": "Syntactic Deobfuscation",
                "score": round(t2_score, 2),
                "status": t2_status,
                "constants_folded": folded,
                "dead_branches_removed": dead_removed,
                "syntax_valid": bool(syntax_valid),
            },
            "tier3_structural_reconstruction": {
                "name": "Structural Reconstruction",
                "score": round(t3_score, 2),
                "status": t3_status,
                "wrappers_removed": wrappers_removed,
                "lambdas_unwrapped": lambdas_unwrapped,
                "secondary_asts_merged": asts_merged,
                "control_flow_restructured": t3.get("control_flow_restructured", False),
            },
            "tier4_semantic_reconstruction": {
                "name": "Semantic Reconstruction",
                "score": round(t4_score, 2),
                "status": t4_status,
                "recovered_functions": rec_funcs,
                "normalized_identifiers": norm_vars,
            },
        }

    @classmethod
    def _calculate_blind_heuristic(
        cls,
        obfuscated_code: str,
        reconstructed_code: str,
        syntax_valid: float,
        syntax_status: str,
        reconstructed_ast: Optional[Dict[str, Any]],
        reconstructed_cfg: Optional[Dict[str, Any]],
        tiers: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Calculates transparent heuristic quality score without ground truth."""
        missing_features: List[str] = []

        # Feature 1: Syntax Validity (Prerequisite, weight 0.25)
        # Note: syntax validity alone gives at most 0.25; invalid syntax zeros out structural scores
        feat_syntax = float(syntax_valid)

        # Feature 2: Structural Plausibility (weight 0.20)
        total_nodes = reconstructed_ast.get("total_nodes", 0) if reconstructed_ast else 0
        depth = reconstructed_ast.get("max_tree_depth", 0) if reconstructed_ast else 0
        if not syntax_valid:
            feat_struct = 0.0
            missing_features.append("reconstructed_ast (syntax invalid)")
        elif reconstructed_ast:
            # Code should have natural node depth (e.g. 2 to 14) and at least some statements
            if 3 <= depth <= 16 and total_nodes >= 5:
                feat_struct = 1.0
            elif total_nodes > 0:
                feat_struct = 0.60
            else:
                feat_struct = 0.20
        else:
            feat_struct = 0.50 if syntax_valid else 0.0
            missing_features.append("reconstructed_ast")

        # Feature 3: CFG Reachability & Coherence (weight 0.20)
        if not syntax_valid:
            feat_cfg = 0.0
            missing_features.append("reconstructed_cfg (syntax invalid)")
        elif reconstructed_cfg and reconstructed_cfg.get("success"):
            metrics = reconstructed_cfg.get("metrics", {})
            nodes = metrics.get("node_count", 0)
            edges = metrics.get("edge_count", 0)
            feat_cfg = 1.0 if (nodes >= 2 and edges >= 1) else 0.70
        else:
            feat_cfg = 0.40 if syntax_valid else 0.0
            missing_features.append("reconstructed_cfg")

        # Feature 4: Dynamic Wrapper Elimination (weight 0.20)
        t3_score = tiers["tier3_structural_reconstruction"]["score"]
        feat_wrapper = float(t3_score)

        # Feature 5: Lexical Naturalness (weight 0.15)
        obf_tokens = max(1, len(obfuscated_code.split()))
        rec_tokens = max(1, len(reconstructed_code.split()))
        ratio = min(rec_tokens, obf_tokens) / max(rec_tokens, obf_tokens)
        feat_lexical = round(min(1.0, 0.40 + (0.60 * ratio)), 3)

        # Weights dictionary for complete transparency
        weights = {
            "syntax_validity": 0.25,
            "structural_plausibility": 0.20,
            "cfg_coherence": 0.20,
            "dynamic_wrapper_elimination": 0.20,
            "lexical_naturalness": 0.15,
        }

        overall = (
            (feat_syntax * weights["syntax_validity"]) +
            (feat_struct * weights["structural_plausibility"]) +
            (feat_cfg * weights["cfg_coherence"]) +
            (feat_wrapper * weights["dynamic_wrapper_elimination"]) +
            (feat_lexical * weights["lexical_naturalness"])
        )
        overall = round(max(0.0, min(1.0, overall)), 4)

        verdict = (
            "High Quality (Heuristic)" if overall >= 0.80 else
            ("Moderate Quality (Heuristic)" if overall >= 0.55 else "Low Quality (Heuristic)")
        )

        heuristic_report = {
            "score": overall,
            "verdict": verdict,
            "weights": weights,
            "feature_values": {
                "syntax_validity": feat_syntax,
                "structural_plausibility": feat_struct,
                "cfg_coherence": feat_cfg,
                "dynamic_wrapper_elimination": feat_wrapper,
                "lexical_naturalness": feat_lexical,
            },
            "missing_features": missing_features,
            "syntax_is_not_correctness_disclaimer": (
                "Syntax validity is a strictly necessary prerequisite for execution, "
                "but does NOT establish semantic correctness, structural fidelity, or equivalence."
            ),
        }

        return {
            "evaluation_mode": "Blind Mode (Unseen Sample - No Ground Truth)",
            "has_ground_truth": False,
            "heuristic_reconstruction_quality": heuristic_report,
            "overall_reconstruction_confidence": overall,
            "reconstruction_confidence": overall,
            "confidence_percentage": int(overall * 100),
            "confidence_verdict": verdict,
            "metric_name": "Reconstruction Quality Score (Heuristic)",
            "syntax_validity_score": feat_syntax,
            "syntax_status": syntax_status,
            "structural_plausibility_score": feat_struct,
            "structural_reconstruction_score": feat_wrapper,
            "cfg_coherence_score": feat_cfg,
            "lexical_readability_score": feat_lexical,
            "semantic_score": tiers["tier4_semantic_reconstruction"]["score"],
            "components": {
                "syntax": feat_syntax,
                "structural_similarity": feat_struct,
                "cfg_similarity": feat_cfg,
                "behavioral_similarity": round((feat_wrapper + feat_lexical) / 2.0, 2),
                "model_confidence": round(feat_wrapper, 2),
            },
            "ast_similarity_score": None,
            "cfg_similarity_score": None,
            "token_similarity_score": None,
            "semantic_similarity_score": None,
            "explanation": (
                "Transparent multi-factor heuristic assessment without ground truth. "
                "Combines syntax validity (25%), AST structural plausibility (20%), CFG reachability (20%), "
                "dynamic execution unwrapping (20%), and lexical naturalness (15%)."
            ),
        }

    @classmethod
    def _calculate_reference_heuristic(
        cls,
        obfuscated_code: str,
        reconstructed_code: str,
        reference_code: str,
        syntax_valid: float,
        syntax_status: str,
        reconstructed_ast: Optional[Dict[str, Any]],
        reconstructed_cfg: Optional[Dict[str, Any]],
        reference_ast: Optional[Dict[str, Any]],
        reference_cfg: Optional[Dict[str, Any]],
        tiers: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Calculates evidence-based score using direct ground-truth comparison."""
        missing_features: List[str] = []

        # 1. Syntax validity (weight 0.15)
        feat_syntax = float(syntax_valid)

        # 2. Hierarchical AST structural similarity (weight 0.35)
        ast_sim = ReconstructionMetrics.ast_structural_similarity(reconstructed_code, reference_code)

        # 3. CFG Graph Similarity (weight 0.20)
        cfg_sim = 0.0
        if reconstructed_cfg and reference_cfg:
            r_nodes = reconstructed_cfg.get("metrics", {}).get("node_count", 0)
            ref_nodes = reference_cfg.get("metrics", {}).get("node_count", 0)
            r_edges = reconstructed_cfg.get("metrics", {}).get("edge_count", 0)
            ref_edges = reference_cfg.get("metrics", {}).get("edge_count", 0)
            node_sim = min(r_nodes, ref_nodes) / max(1, max(r_nodes, ref_nodes))
            edge_sim = min(r_edges, ref_edges) / max(1, max(r_edges, ref_edges))
            cfg_sim = round((node_sim * 0.5) + (edge_sim * 0.5), 3)
        else:
            missing_features.append("reconstructed_or_reference_cfg")
            cfg_sim = ast_sim  # fallback to AST similarity if CFG missing

        # 4. Token-level F1 similarity (weight 0.15)
        token_f1 = ReconstructionMetrics.token_level_f1(reconstructed_code, reference_code)

        # 5. Interface & Function signature preservation (weight 0.15)
        func_sim = 0.50
        if reconstructed_ast and reference_ast:
            r_funcs = {f["name"] for f in reconstructed_ast.get("functions", [])}
            ref_funcs = {f["name"] for f in reference_ast.get("functions", [])}
            if ref_funcs:
                func_sim = round(len(r_funcs & ref_funcs) / len(ref_funcs), 3)
            else:
                func_sim = 1.0 if not r_funcs else 0.80
        else:
            missing_features.append("reconstructed_or_reference_ast_functions")

        weights = {
            "syntax_validity": 0.15,
            "ast_structural_similarity": 0.35,
            "cfg_similarity": 0.20,
            "token_f1_similarity": 0.15,
            "interface_preservation": 0.15,
        }

        overall = (
            (feat_syntax * weights["syntax_validity"]) +
            (ast_sim * weights["ast_structural_similarity"]) +
            (cfg_sim * weights["cfg_similarity"]) +
            (token_f1 * weights["token_f1_similarity"]) +
            (func_sim * weights["interface_preservation"])
        )
        overall = round(max(0.0, min(1.0, overall)), 4)

        verdict = (
            "High Quality (Heuristic)" if overall >= 0.80 else
            ("Moderate Quality (Heuristic)" if overall >= 0.55 else "Low Quality (Heuristic)")
        )

        heuristic_report = {
            "score": overall,
            "verdict": verdict,
            "weights": weights,
            "feature_values": {
                "syntax_validity": feat_syntax,
                "ast_structural_similarity": ast_sim,
                "cfg_similarity": cfg_sim,
                "token_f1_similarity": token_f1,
                "interface_preservation": func_sim,
            },
            "missing_features": missing_features,
            "syntax_is_not_correctness_disclaimer": (
                "AST structural similarity and token overlap measure syntactic alignment, "
                "which correlates with but does not guarantee dynamic behavioral equivalence."
            ),
        }

        t3_score = tiers["tier3_structural_reconstruction"]["score"]

        return {
            "evaluation_mode": "Reference Mode (Evaluated Against Ground Truth)",
            "has_ground_truth": True,
            "heuristic_reconstruction_quality": heuristic_report,
            "overall_reconstruction_confidence": overall,
            "reconstruction_confidence": overall,
            "confidence_percentage": int(overall * 100),
            "confidence_verdict": verdict,
            "metric_name": "Reconstruction Quality Score (Heuristic - Ground Truth Referenced)",
            "syntax_validity_score": feat_syntax,
            "syntax_status": syntax_status,
            "ast_similarity_score": ast_sim,
            "cfg_similarity_score": cfg_sim,
            "token_similarity_score": token_f1,
            "semantic_similarity_score": func_sim,
            "structural_plausibility_score": ast_sim,
            "cfg_coherence_score": cfg_sim,
            "lexical_readability_score": token_f1,
            "components": {
                "syntax": feat_syntax,
                "structural_similarity": ast_sim,
                "cfg_similarity": cfg_sim,
                "behavioral_similarity": func_sim,
                "model_confidence": round(t3_score, 2),
            },
            "explanation": (
                "Calculated by comparing the reconstructed candidate directly against the reference source code. "
                "Combines syntax validity (15%), hierarchical AST similarity (35%), CFG graph similarity (20%), "
                "token-level F1 (15%), and function interface preservation (15%)."
            ),
        }

    @classmethod
    def _apply_calibration(cls, res: Dict[str, Any], has_reference: bool) -> Optional[Dict[str, Any]]:
        """Applies empirical calibration parameters if available."""
        if cls._calibration_params is None:
            cls.load_calibration_parameters()

        if not cls._calibration_params:
            return {
                "calibrated_probability": None,
                "status": "uncalibrated_heuristic_only",
                "note": "Empirical calibration parameters not yet fitted. Run scripts/calibrate_confidence.py.",
            }

        try:
            params = cls._calibration_params
            coefs = params.get("coefficients", {})
            intercept = params.get("intercept", 0.0)

            # Features vector: syntax, ast_sim, cfg_sim, token_f1, heuristic_score
            feat_syntax = res.get("syntax_validity_score", 0.0)
            feat_ast = res.get("ast_similarity_score") or res.get("structural_plausibility_score", 0.0)
            feat_cfg = res.get("cfg_similarity_score") or res.get("cfg_coherence_score", 0.0)
            feat_f1 = res.get("token_similarity_score") or res.get("lexical_readability_score", 0.0)
            feat_h = res.get("overall_reconstruction_confidence", 0.0)

            z = intercept + (
                coefs.get("syntax", 0.0) * feat_syntax +
                coefs.get("ast_similarity", 0.0) * feat_ast +
                coefs.get("cfg_similarity", 0.0) * feat_cfg +
                coefs.get("token_f1", 0.0) * feat_f1 +
                coefs.get("heuristic_score", 0.0) * feat_h
            )
            prob = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, z))))

            return {
                "calibrated_probability": round(prob, 4),
                "calibration_method": params.get("method", "Platt Scaling (Logistic Regression)"),
                "calibration_split": params.get("fit_partition", "Validation (P071 - P085)"),
                "test_brier_score": params.get("test_brier_score"),
                "test_ece": params.get("test_ece"),
                "status": "calibrated",
                "disclaimer": (
                    "Probability of behavioral correctness under benign test suite. "
                    "Does not constitute proof of semantic equivalence across arbitrary unseen inputs."
                ),
            }
        except Exception as e:
            logger.warning(f"Failed to apply calibration: {e}")
            return {
                "calibrated_probability": None,
                "status": "calibration_computation_error",
                "error": str(e),
            }
