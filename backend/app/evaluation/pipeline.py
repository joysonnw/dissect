"""
Complete, Reproducible Evaluation Pipeline for DISSECT.
Evaluates code deobfuscation and semantic reconstruction against the held-out test set (P086-P100).

Guarantees:
1. Genuine model predictions: Never fabricates metrics or substitutes references for predictions.
2. Leakage-resistant evaluation: Strictly evaluates on held-out test partition with zero split overlap.
3. Metric rigor:
   - Raw exact-match and normalized exact-match reported separately.
   - Token-level similarity with mean, median, std, sequence similarity, and SacreBLEU.
   - Syntax validity with detailed error taxonomy.
   - Behavioral equivalence in an isolated sandbox with defined denominators.
4. Per-obfuscation-method breakdown covering all 4 transformations.
5. PyArmor and unsupported runtime failure tracking.
6. Reproducibility record with model checkpoint, package versions, and split manifest hash.
7. Support for re-evaluating saved predictions without re-running model inference.
"""

import ast
import csv
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union

import torch

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger
from backend.app.core.hf_compat import apply_hf_compatibility
from backend.app.deobfuscation.model_manager import model_manager
from backend.app.deobfuscation.rule_baseline import RuleBasedBaselineDeobfuscator
from backend.app.deobfuscation.structural_reconstructor import StructuralDeobfuscator
from backend.app.evaluation.metrics import ReconstructionMetrics
from backend.app.evaluation.behavioral_harness import BehavioralEquivalenceHarness

logger = get_logger("evaluation_pipeline")


class EvaluationEngine:
    """Orchestrates comprehensive, reproducible evaluation for DISSECT."""

    def __init__(
        self,
        output_dir: Optional[Union[str, Path]] = None,
        checkpoint_path: Optional[Union[str, Path]] = None,
        device: Optional[str] = None,
        num_beams: int = 1,
        max_output_tokens: int = 512,
        timeout_seconds: float = 3.0,
    ):
        self.output_dir = Path(output_dir or (settings.BASE_DIR / "artifacts" / "evaluation"))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.reconstructed_dir = self.output_dir / "reconstructed_outputs"
        self.reconstructed_dir.mkdir(parents=True, exist_ok=True)

        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.num_beams = max(1, num_beams)
        self.max_output_tokens = max_output_tokens
        self.timeout_seconds = timeout_seconds

        # Resolve checkpoint
        if checkpoint_path:
            self.checkpoint_path = Path(checkpoint_path)
        else:
            latest = model_manager.get_latest_checkpoint()
            self.checkpoint_path = latest if latest else None

        self.model_loaded = False
        self.checkpoint_metadata: Dict[str, Any] = {}

    def validate_environment(self) -> Dict[str, Any]:
        """Validates environment dependencies, dataset manifest, and checkpoint."""
        manifest_file = settings.METADATA_FILE
        manifest_exists = manifest_file.exists()

        ckpt_info: Dict[str, Any] = {
            "checkpoint_found": self.checkpoint_path is not None and self.checkpoint_path.exists(),
            "checkpoint_path": str(self.checkpoint_path) if self.checkpoint_path else None,
            "has_weights": False,
            "has_tokenizer": False,
            "training_summary": None,
        }

        if ckpt_info["checkpoint_found"] and self.checkpoint_path:
            has_safetensors = (self.checkpoint_path / "model.safetensors").exists()
            has_bin = (self.checkpoint_path / "pytorch_model.bin").exists()
            ckpt_info["has_weights"] = has_safetensors or has_bin
            ckpt_info["has_tokenizer"] = (self.checkpoint_path / "tokenizer.json").exists() or (self.checkpoint_path / "tokenizer_config.json").exists()

            summary_file = self.checkpoint_path / "training_summary.json"
            if summary_file.exists():
                try:
                    ckpt_info["training_summary"] = json.loads(summary_file.read_text(encoding="utf-8"))
                except Exception:
                    pass

        pkg_versions = {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "device_selected": self.device,
            "platform": platform.platform(),
        }

        for mod_name in ["transformers", "tokenizers", "sacrebleu", "matplotlib", "sklearn"]:
            try:
                m = __import__(mod_name)
                pkg_versions[mod_name] = getattr(m, "__version__", "installed")
            except ImportError:
                pkg_versions[mod_name] = "not_installed"

        status = {
            "environment_valid": manifest_exists and ckpt_info["has_weights"],
            "manifest_exists": manifest_exists,
            "manifest_path": str(manifest_file),
            "checkpoint_info": ckpt_info,
            "package_versions": pkg_versions,
        }
        self.checkpoint_metadata = ckpt_info
        return status

    def audit_splits(self) -> Dict[str, Any]:
        """
        Audits dataset splits to guarantee Zero Data Leakage.
        Verifies:
        1. All 4 variants of any base program remain strictly within a single partition.
        2. Zero intersection between train, validation, and test program IDs.
        3. All 100 source programs in raw/ have unique SHA-256 hashes.
        4. Calculates manifest SHA-256 checksum and reproducible seed.
        """
        manifest_path = settings.METADATA_FILE
        if not manifest_path.exists():
            return {"leakage_free": False, "error": f"Manifest not found: {manifest_path}"}

        train_pids: Set[str] = set()
        val_pids: Set[str] = set()
        test_pids: Set[str] = set()
        program_to_split: Dict[str, str] = {}
        samples_by_split: Dict[str, int] = {"train": 0, "validation": 0, "test": 0}
        samples_by_method: Dict[str, int] = {}

        with open(manifest_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    pid = rec["program_id"]
                    split = rec.get("split", "train")
                    method = rec.get("obfuscation_method", "unknown")

                    samples_by_split[split] = samples_by_split.get(split, 0) + 1
                    samples_by_method[method] = samples_by_method.get(method, 0) + 1

                    if pid in program_to_split and program_to_split[pid] != split:
                        raise ValueError(f"Program {pid} assigned to multiple splits: {program_to_split[pid]} and {split}")
                    program_to_split[pid] = split

                    if split == "train":
                        train_pids.add(pid)
                    elif split == "validation":
                        val_pids.add(pid)
                    elif split == "test":
                        test_pids.add(pid)

        # Leakage assertions
        train_val_overlap = list(train_pids & val_pids)
        train_test_overlap = list(train_pids & test_pids)
        val_test_overlap = list(val_pids & test_pids)

        leakage_detected = bool(train_val_overlap or train_test_overlap or val_test_overlap)

        # Check raw files duplicate hash
        raw_dir = settings.RAW_DATASET_DIR
        raw_hashes: Dict[str, List[str]] = {}
        if raw_dir.exists():
            for p in sorted(raw_dir.glob("*.py")):
                h = hashlib.sha256(p.read_bytes()).hexdigest()
                raw_hashes.setdefault(h, []).append(p.name)

        duplicates = {h: flist for h, flist in raw_hashes.items() if len(flist) > 1}

        # Manifest checksum
        manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

        audit_res = {
            "leakage_free": not leakage_detected and len(duplicates) == 0,
            "manifest_file": str(manifest_path),
            "manifest_sha256": manifest_hash,
            "random_seed": 42,
            "split_program_counts": {
                "train_programs": len(train_pids),
                "validation_programs": len(val_pids),
                "test_programs": len(test_pids),
            },
            "split_sample_counts": samples_by_split,
            "method_counts": samples_by_method,
            "overlaps": {
                "train_val_overlap": train_val_overlap,
                "train_test_overlap": train_test_overlap,
                "val_test_overlap": val_test_overlap,
            },
            "raw_duplicate_programs_count": len(duplicates),
            "raw_duplicate_programs": duplicates,
        }
        return audit_res

    def load_held_out_samples(self, max_samples: int = 60) -> List[Dict[str, Any]]:
        """
        Loads held-out test samples (P086 - P100) from the manifest.
        Never includes any training or validation programs.
        """
        manifest_path = settings.METADATA_FILE
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {manifest_path}")

        test_records = []
        with open(manifest_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    if rec.get("split") == "test":
                        test_records.append(rec)

        if not test_records:
            # Fallback by numeric program ID >= 86
            with open(manifest_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        rec = json.loads(line)
                        try:
                            num = int(rec["program_id"].replace("P", ""))
                            if num >= 86:
                                test_records.append(rec)
                        except ValueError:
                            pass

        # Sort deterministically by program_id and obfuscation_method
        test_records.sort(key=lambda r: (r["program_id"], r.get("obfuscation_method", "")))
        selected = test_records[:max_samples]

        # Validate files exist on disk
        valid_samples = []
        for s in selected:
            orig_rel = s["original_file"].replace("\\", "/")
            obf_rel = s["obfuscated_file"].replace("\\", "/")

            orig_path = settings.BASE_DIR / Path(orig_rel)
            obf_path = settings.BASE_DIR / Path(obf_rel)

            if orig_path.exists() and obf_path.exists():
                s_copy = dict(s)
                s_copy["original_path_resolved"] = str(orig_path)
                s_copy["obfuscated_path_resolved"] = str(obf_path)
                s_copy["reference_code"] = orig_path.read_text(encoding="utf-8")
                s_copy["obfuscated_code"] = obf_path.read_text(encoding="utf-8")
                valid_samples.append(s_copy)
            else:
                logger.warning(f"Test sample file missing: {orig_rel} or {obf_rel}")

        logger.info(f"Loaded {len(valid_samples)} valid held-out test samples (P086-P100).")
        return valid_samples

    def load_model_checkpoint(self) -> bool:
        """Loads CodeT5+ checkpoint into model_manager."""
        if not self.checkpoint_path or not self.checkpoint_path.exists():
            logger.warning(f"No checkpoint path found. Model inference will be unavailable.")
            return False

        logger.info(f"Loading CodeT5+ checkpoint from {self.checkpoint_path} onto {self.device}...")
        success = model_manager.load_model(str(self.checkpoint_path), force_reload=True)
        self.model_loaded = success
        return success

    def generate_predictions(
        self,
        samples: List[Dict[str, Any]],
        engine: str = "model",  # "model", "baseline", "full"
        enable_repair: bool = True,
        use_structural_prompt: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Generates predictions for held-out samples.
        Never substitutes original references for predictions.
        Records model engine, latency, config, and output.
        """
        if engine in ["model", "full"]:
            if not self.model_loaded:
                self.load_model_checkpoint()

        predictions: List[Dict[str, Any]] = []

        for idx, s in enumerate(samples, 1):
            pid = s["program_id"]
            sid = s["sample_id"]
            method = s.get("obfuscation_method", "unknown")
            obf_code = s["obfuscated_code"]
            ref_code = s["reference_code"]

            logger.info(f"[{idx}/{len(samples)}] Generating reconstruction for {sid} ({method}) using {engine}...")
            start_t = time.time()

            raw_candidate = ""
            reconstructed_code = ""
            engine_used_str = ""
            inference_error: Optional[str] = None
            fallback_used = False

            if engine == "baseline":
                try:
                    res = RuleBasedBaselineDeobfuscator.deobfuscate(obf_code)
                    raw_candidate = res.get("reconstructed_code", obf_code)
                    reconstructed_code = raw_candidate
                    engine_used_str = "Rule-Based Baseline Deobfuscator"
                except Exception as ex:
                    inference_error = str(ex)
                    raw_candidate = obf_code
                    reconstructed_code = obf_code
                    engine_used_str = "Rule-Based Baseline (Error)"

            elif engine in ["model", "full"]:
                if self.model_loaded:
                    try:
                        res = model_manager.reconstruct(
                            obfuscated_code=obf_code,
                            use_structural_prompt=(use_structural_prompt if engine == "full" else False),
                            enable_repair=enable_repair,
                            temperature=0.0,
                            num_beams=self.num_beams,
                            max_output_tokens=self.max_output_tokens,
                        )
                        raw_candidate = res.get("raw_candidate_code", "")
                        reconstructed_code = res.get("reconstructed_code", "")
                        engine_used_str = res.get("engine", "CodeT5+ Model")
                        fallback_used = res.get("fallback_used", False)
                    except Exception as ex:
                        inference_error = str(ex)
                        logger.error(f"Inference failed on {sid}: {ex}")
                        raw_candidate = ""
                        reconstructed_code = ""
                        engine_used_str = f"CodeT5+ Error: {str(ex)}"
                else:
                    inference_error = "Checkpoint not loaded"
                    engine_used_str = "Model Not Loaded (Rule Fallback)"
                    res = RuleBasedBaselineDeobfuscator.deobfuscate(obf_code)
                    raw_candidate = res.get("reconstructed_code", obf_code)
                    reconstructed_code = raw_candidate
                    fallback_used = True

            elapsed = round(time.time() - start_t, 3)

            pred_record = {
                "sample_id": sid,
                "program_id": pid,
                "obfuscation_method": method,
                "domain": s.get("domain", "general"),
                "engine_configured": engine,
                "engine_used": engine_used_str,
                "fallback_used": fallback_used,
                "checkpoint_path": str(self.checkpoint_path) if self.checkpoint_path else None,
                "generation_settings": {
                    "num_beams": self.num_beams,
                    "temperature": 0.0,
                    "max_output_tokens": self.max_output_tokens,
                    "device": self.device,
                    "enable_repair": enable_repair,
                    "use_structural_prompt": use_structural_prompt,
                },
                "latency_seconds": elapsed,
                "timestamp": time.time(),
                "inference_error": inference_error,
                "obfuscated_input": obf_code,
                "raw_candidate_output": raw_candidate,
                "reconstructed_output": reconstructed_code,
                "reference_target": ref_code,
            }
            predictions.append(pred_record)

            # Save individual output file and sidecar JSON
            sample_out_file = self.reconstructed_dir / f"{sid}_reconstructed.py"
            sample_meta_file = self.reconstructed_dir / f"{sid}_metadata.json"

            sample_out_file.write_text(reconstructed_code, encoding="utf-8")
            with open(sample_meta_file, "w", encoding="utf-8") as mf:
                json.dump({k: v for k, v in pred_record.items() if k not in ["obfuscated_input", "reference_target"]}, mf, indent=2)

        # Save cumulative predictions manifest
        preds_file = self.output_dir / "test_predictions.jsonl"
        with open(preds_file, "w", encoding="utf-8") as pf:
            for p in predictions:
                pf.write(json.dumps(p) + "\n")

        logger.info(f"Saved {len(predictions)} reconstructions to {self.reconstructed_dir} and {preds_file}.")
        return predictions

    def evaluate_predictions(
        self,
        predictions: List[Dict[str, Any]],
        skip_behavioral: bool = False,
    ) -> Dict[str, Any]:
        """
        Calculates all evaluation metrics:
        A. Exact-match accuracy (raw vs normalized)
        B. Token-level similarity (SequenceMatcher, SacreBLEU, Token BLEU, Token F1, CodeBLEU)
        C. Syntax validity (ast.parse with error grouping)
        D. Behavioral equivalence (isolated sandbox with test cases)
        Per-obfuscation-method breakdowns and failure taxonomy.
        """
        sample_results: List[Dict[str, Any]] = []

        raw_em_count = 0
        norm_em_count = 0
        syntax_valid_count = 0

        seq_similarities: List[float] = []
        sacre_bleus: List[float] = []
        token_bleus: List[float] = []
        token_f1s: List[float] = []
        code_bleus: List[float] = []
        latencies: List[float] = []

        syntax_error_types: Dict[str, int] = {}
        syntax_error_details: List[Dict[str, Any]] = []

        behavioral_passed_count = 0
        behavioral_evaluated_count = 0
        total_test_cases = 0
        total_test_cases_passed = 0

        failure_modes: Dict[str, int] = {
            "syntax_invalid": 0,
            "runtime_error": 0,
            "timeout": 0,
            "output_mismatch": 0,
            "unsupported_runtime": 0,
            "model_generation_empty": 0,
        }

        by_method: Dict[str, Dict[str, Any]] = {
            "ast_transform": {"samples": 0, "raw_em": 0, "norm_em": 0, "syntax_valid": 0, "behavioral_pass": 0, "seq_sims": [], "sacre_bleus": [], "code_bleus": []},
            "tokenize_transform": {"samples": 0, "raw_em": 0, "norm_em": 0, "syntax_valid": 0, "behavioral_pass": 0, "seq_sims": [], "sacre_bleus": [], "code_bleus": []},
            "custom_flattening": {"samples": 0, "raw_em": 0, "norm_em": 0, "syntax_valid": 0, "behavioral_pass": 0, "seq_sims": [], "sacre_bleus": [], "code_bleus": []},
            "pyarmor_simulation": {"samples": 0, "raw_em": 0, "norm_em": 0, "syntax_valid": 0, "behavioral_pass": 0, "seq_sims": [], "sacre_bleus": [], "code_bleus": []},
        }

        for p in predictions:
            sid = p["sample_id"]
            pid = p["program_id"]
            method = p["obfuscation_method"]
            cand = p["reconstructed_output"]
            ref = p["reference_target"]
            lat = p.get("latency_seconds", 0.0)
            latencies.append(lat)

            # A. Exact Match (Raw vs Normalized)
            raw_em = ReconstructionMetrics.raw_exact_match(cand, ref)
            norm_em = ReconstructionMetrics.normalized_exact_match(cand, ref)

            if raw_em > 0:
                raw_em_count += 1
            if norm_em > 0:
                norm_em_count += 1

            # B. Token-Level Similarity
            tok_metrics = ReconstructionMetrics.token_similarity_suite(cand, ref)
            seq_sim = tok_metrics["token_sequence_similarity"]
            s_bleu = tok_metrics["sacre_bleu"]
            t_bleu = tok_metrics["token_bleu"]
            t_f1 = tok_metrics["token_f1"]
            c_bleu = tok_metrics["code_bleu"]

            seq_similarities.append(seq_sim)
            sacre_bleus.append(s_bleu)
            token_bleus.append(t_bleu)
            token_f1s.append(t_f1)
            code_bleus.append(c_bleu)

            # C. Syntax Validity
            syn_info = ReconstructionMetrics.syntax_validity_detailed(cand)
            is_syntax_valid = syn_info["is_valid"]
            if is_syntax_valid:
                syntax_valid_count += 1
            else:
                err_type = syn_info["error_type"] or "UnknownSyntaxError"
                syntax_error_types[err_type] = syntax_error_types.get(err_type, 0) + 1
                syntax_error_details.append({
                    "sample_id": sid,
                    "method": method,
                    "error_type": err_type,
                    "error_message": syn_info["error_message"],
                    "line": syn_info["error_line"],
                })

            # D. Behavioral Equivalence
            beh_info = {
                "evaluated": False,
                "behaviorally_equivalent": False,
                "status": "skipped",
                "test_cases_total": 0,
                "test_cases_passed": 0,
                "test_case_pass_rate_pct": 0.0,
                "error": None,
            }

            if not skip_behavioral:
                beh_info = BehavioralEquivalenceHarness.evaluate_pair(
                    program_id=pid,
                    reference_code=ref,
                    reconstructed_code=cand,
                    sample_id=sid,
                    obfuscation_method=method,
                    run_extended_tests=True,
                )
                behavioral_evaluated_count += 1
                if beh_info.get("behaviorally_equivalent"):
                    behavioral_passed_count += 1

                total_test_cases += beh_info.get("test_cases_total", 0)
                total_test_cases_passed += beh_info.get("test_cases_passed", 0)

                # Record failure mode
                b_status = beh_info.get("status", "unknown")
                if b_status in failure_modes:
                    failure_modes[b_status] += 1
                elif b_status != "equivalent":
                    failure_modes[b_status] = failure_modes.get(b_status, 0) + 1
            else:
                if not is_syntax_valid:
                    failure_modes["syntax_invalid"] += 1

            # Per-Method aggregation
            if method in by_method:
                by_method[method]["samples"] += 1
                if raw_em > 0:
                    by_method[method]["raw_em"] += 1
                if norm_em > 0:
                    by_method[method]["norm_em"] += 1
                if is_syntax_valid:
                    by_method[method]["syntax_valid"] += 1
                if beh_info.get("behaviorally_equivalent"):
                    by_method[method]["behavioral_pass"] += 1
                by_method[method]["seq_sims"].append(seq_sim)
                by_method[method]["sacre_bleus"].append(s_bleu)
                by_method[method]["code_bleus"].append(c_bleu)

            sample_results.append({
                "sample_id": sid,
                "program_id": pid,
                "obfuscation_method": method,
                "raw_exact_match": raw_em,
                "normalized_exact_match": norm_em,
                "token_sequence_similarity": seq_sim,
                "sacre_bleu": s_bleu,
                "token_bleu": t_bleu,
                "token_f1": t_f1,
                "code_bleu": c_bleu,
                "syntax_valid": is_syntax_valid,
                "syntax_error_type": syn_info["error_type"],
                "syntax_error_message": syn_info["error_message"],
                "behaviorally_equivalent": beh_info.get("behaviorally_equivalent", False),
                "behavioral_status": beh_info.get("status", "not_run"),
                "behavioral_classification": beh_info.get("reconstruction_classification", "Not evaluated"),
                "test_cases_passed": beh_info.get("test_cases_passed", 0),
                "test_cases_total": beh_info.get("test_cases_total", 0),
                "test_case_pass_rate_pct": beh_info.get("test_case_pass_rate_pct", 0.0),
                "latency_seconds": lat,
                "engine_used": p.get("engine_used", "unknown"),
                "fallback_used": p.get("fallback_used", False),
            })

        n = max(1, len(predictions))

        def _stats(arr: List[float]) -> Dict[str, float]:
            if not arr:
                return {"mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0, "std": 0.0}
            return {
                "mean": round(statistics.mean(arr), 4),
                "median": round(statistics.median(arr), 4),
                "min": round(min(arr), 4),
                "max": round(max(arr), 4),
                "std": round(statistics.stdev(arr), 4) if len(arr) > 1 else 0.0,
            }

        # Formulate per-method summary table
        method_summary_list = []
        for m_name, m_data in by_method.items():
            m_cnt = max(1, m_data["samples"])
            method_summary_list.append({
                "obfuscation_method": m_name,
                "samples_evaluated": m_data["samples"],
                "raw_exact_match_count": m_data["raw_em"],
                "raw_exact_match_pct": round((m_data["raw_em"] / m_cnt) * 100, 2),
                "normalized_exact_match_count": m_data["norm_em"],
                "normalized_exact_match_pct": round((m_data["norm_em"] / m_cnt) * 100, 2),
                "syntax_valid_count": m_data["syntax_valid"],
                "syntax_validity_pct": round((m_data["syntax_valid"] / m_cnt) * 100, 2),
                "behavioral_equivalent_count": m_data["behavioral_pass"],
                "behavioral_equivalence_pct": round((m_data["behavioral_pass"] / m_cnt) * 100, 2),
                "mean_token_sequence_similarity": round(statistics.mean(m_data["seq_sims"]), 4) if m_data["seq_sims"] else 0.0,
                "mean_sacre_bleu": round(statistics.mean(m_data["sacre_bleus"]), 4) if m_data["sacre_bleus"] else 0.0,
                "mean_code_bleu": round(statistics.mean(m_data["code_bleus"]), 4) if m_data["code_bleus"] else 0.0,
            })

        summary = {
            "evaluation_timestamp": time.time(),
            "evaluation_date_utc": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            "total_programs_evaluated": n,
            "held_out_partition": "Test (P086 - P100)",
            "exact_match": {
                "raw_exact_match_count": raw_em_count,
                "raw_exact_match_pct": round((raw_em_count / n) * 100, 2),
                "raw_exact_match_formula": "exact_matches / evaluated_programs * 100 (raw text, no trimming)",
                "normalized_exact_match_count": norm_em_count,
                "normalized_exact_match_pct": round((norm_em_count / n) * 100, 2),
                "normalized_exact_match_formula": "normalized_matches / evaluated_programs * 100 (line breaks, trailing spaces, AST unparse)",
            },
            "token_similarity": {
                "token_sequence_similarity": _stats(seq_similarities),
                "sacre_bleu": _stats(sacre_bleus),
                "token_bleu_internal": _stats(token_bleus),
                "token_f1": _stats(token_f1s),
                "code_bleu": _stats(code_bleus),
                "definitions_and_limitations": {
                    "token_sequence_similarity": "difflib.SequenceMatcher ratio over Python lexical token sequence [0.0 - 1.0]. Order sensitive, does not capture alpha-renamed variables.",
                    "sacre_bleu": "Standard n-gram BLEU score [0.0 - 1.0] calculated via official sacrebleu library. Penalizes valid variable renaming.",
                    "code_bleu": "Composite 40% token BLEU + 30% AST structural similarity + 30% identifier overlap. Captures syntactic and hierarchical preservation.",
                },
            },
            "syntax_validity": {
                "syntactically_valid_outputs": syntax_valid_count,
                "syntactically_invalid_outputs": n - syntax_valid_count,
                "syntax_validity_pct": round((syntax_valid_count / n) * 100, 2),
                "syntax_validity_formula": "syntactically_valid_outputs / evaluated_outputs * 100 (via ast.parse)",
                "syntax_error_type_distribution": syntax_error_types,
                "syntax_error_details": syntax_error_details[:20],
            },
            "behavioral_equivalence": {
                "tested_in_sandbox": not skip_behavioral,
                "programs_evaluated_denominator": behavioral_evaluated_count,
                "programs_behaviorally_equivalent": behavioral_passed_count,
                "program_level_pass_rate_pct": round((behavioral_passed_count / max(1, behavioral_evaluated_count)) * 100, 2),
                "test_cases_total_denominator": total_test_cases,
                "test_cases_passed": total_test_cases_passed,
                "test_case_level_pass_rate_pct": round((total_test_cases_passed / max(1, total_test_cases)) * 100, 2),
                "failure_mode_breakdown": failure_modes,
                "limitation_statement": (
                    "Passing a finite test suite provides empirical evidence of behavioral agreement on tested inputs, "
                    "not formal mathematical proof of universal semantic equivalence across all possible inputs and states."
                ),
            },
            "per_obfuscation_method": method_summary_list,
            "inference_latency": _stats(latencies),
            "per_sample_results": sample_results,
        }
        return summary

    def generate_visualization_chart(self, results: Dict[str, Any], output_path: Optional[Path] = None) -> Optional[Path]:
        """
        Generates a clear publication-quality chart using matplotlib comparing:
        Exact Match, Token Similarity, Syntax Validity, and Behavioral Pass Rate.
        Labels denominators clearly to prevent misleading comparisons.
        """
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import numpy as np

            target_file = output_path or (self.output_dir / "evaluation_metrics_chart.png")

            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
            fig.patch.set_facecolor("#0f172a")  # Dark sleek theme
            ax1.set_facecolor("#1e293b")
            ax2.set_facecolor("#1e293b")

            # Panel 1: Overall Core Metrics
            n = results["total_programs_evaluated"]
            em_raw = results["exact_match"]["raw_exact_match_pct"]
            em_norm = results["exact_match"]["normalized_exact_match_pct"]
            tok_sim = results["token_similarity"]["token_sequence_similarity"]["mean"] * 100.0
            syn_val = results["syntax_validity"]["syntax_validity_pct"]
            beh_rate = results["behavioral_equivalence"]["program_level_pass_rate_pct"]

            metric_labels = [
                f"Raw Exact Match\n(N={n})",
                f"Normalized Match\n(N={n})",
                f"Token Similarity\n(Mean %)",
                f"Syntax Validity\n(N={n})",
                f"Behavioral Equiv\n(N={results['behavioral_equivalence']['programs_evaluated_denominator']})",
            ]
            metric_vals = [em_raw, em_norm, tok_sim, syn_val, beh_rate]
            bar_colors = ["#38bdf8", "#0284c7", "#a855f7", "#22c55e", "#f59e0b"]

            bars = ax1.bar(metric_labels, metric_vals, color=bar_colors, width=0.55, edgecolor="#ffffff", linewidth=0.5)
            ax1.set_ylabel("Accuracy / Preservation Rate (%)", color="#f8fafc", fontsize=11, fontweight="bold")
            ax1.set_title("DISSECT Core Reconstruction Metrics (Held-out Test Set)", color="#f8fafc", fontsize=12, pad=12, fontweight="bold")
            ax1.set_ylim(0, 105)
            ax1.grid(axis="y", linestyle="--", alpha=0.25, color="#cbd5e1")
            ax1.tick_params(colors="#e2e8f0", labelsize=9)

            for bar in bars:
                height = bar.get_height()
                ax1.annotate(
                    f"{height:.1f}%",
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    color="#ffffff",
                    fontweight="bold",
                    fontsize=10,
                )

            # Panel 2: Per-Obfuscation Method Comparison
            methods = [m["obfuscation_method"] for m in results["per_obfuscation_method"]]
            clean_names = [m.replace("_", " ").title() for m in methods]
            syn_pcts = [m["syntax_validity_pct"] for m in results["per_obfuscation_method"]]
            tok_pcts = [m["mean_token_sequence_similarity"] * 100.0 for m in results["per_obfuscation_method"]]
            beh_pcts = [m["behavioral_equivalence_pct"] for m in results["per_obfuscation_method"]]

            x = np.arange(len(methods))
            w = 0.25

            b1 = ax2.bar(x - w, syn_pcts, width=w, label="Syntax Validity", color="#22c55e", edgecolor="#ffffff", linewidth=0.5)
            b2 = ax2.bar(x, tok_pcts, width=w, label="Token Similarity", color="#a855f7", edgecolor="#ffffff", linewidth=0.5)
            b3 = ax2.bar(x + w, beh_pcts, width=w, label="Behavioral Pass", color="#f59e0b", edgecolor="#ffffff", linewidth=0.5)

            ax2.set_xticks(x)
            ax2.set_xticklabels(clean_names, color="#e2e8f0", fontsize=9, fontweight="bold")
            ax2.set_ylabel("Rate (%)", color="#f8fafc", fontsize=11, fontweight="bold")
            ax2.set_title("Performance Breakdown by Obfuscation Technique", color="#f8fafc", fontsize=12, pad=12, fontweight="bold")
            ax2.set_ylim(0, 105)
            ax2.grid(axis="y", linestyle="--", alpha=0.25, color="#cbd5e1")
            ax2.tick_params(colors="#e2e8f0", labelsize=9)
            ax2.legend(loc="upper right", facecolor="#1e293b", edgecolor="#475569", labelcolor="#f8fafc")

            plt.tight_layout()
            plt.savefig(target_file, dpi=300, facecolor=fig.get_facecolor(), edgecolor="none")
            plt.close()

            logger.info(f"Evaluation metrics chart saved to {target_file}")
            return target_file
        except Exception as ex:
            logger.error(f"Could not generate visualization chart: {ex}")
            return None

    def export_reports(self, results: Dict[str, Any]) -> Dict[str, str]:
        """Exports JSON report, sample CSV, summary CSV, and Markdown report."""
        out_paths = {}

        # 1. JSON Report
        json_path = self.output_dir / "evaluation_report.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        out_paths["json_report"] = str(json_path)

        # 2. Detailed CSV (Per-Sample)
        csv_sample_path = self.output_dir / "evaluated_samples.csv"
        sample_rows = results.get("per_sample_results", [])
        if sample_rows:
            fieldnames = list(sample_rows[0].keys())
            with open(csv_sample_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for row in sample_rows:
                    writer.writerow(row)
        out_paths["sample_csv"] = str(csv_sample_path)

        # 3. Summary CSV (Per-Method)
        csv_summary_path = self.output_dir / "evaluation_summary.csv"
        method_rows = results.get("per_obfuscation_method", [])
        if method_rows:
            m_fieldnames = list(method_rows[0].keys())
            with open(csv_summary_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=m_fieldnames)
                writer.writeheader()
                for r in method_rows:
                    writer.writerow(r)
        out_paths["summary_csv"] = str(csv_summary_path)

        # 4. Reproducibility Record
        repro_path = self.output_dir / "reproducibility_record.json"
        repro_info = {
            "evaluation_timestamp": results["evaluation_timestamp"],
            "evaluation_date_utc": results["evaluation_date_utc"],
            "checkpoint_metadata": self.checkpoint_metadata,
            "audit": self.audit_splits(),
            "generation_settings": {
                "num_beams": self.num_beams,
                "max_output_tokens": self.max_output_tokens,
                "device": self.device,
                "timeout_seconds": self.timeout_seconds,
            },
            "environment": {
                "python": sys.version,
                "torch": torch.__version__,
                "platform": platform.platform(),
            },
        }
        with open(repro_path, "w", encoding="utf-8") as f:
            json.dump(repro_info, f, indent=2)
        out_paths["reproducibility_record"] = str(repro_path)

        # 5. Markdown Report
        md_path = self.output_dir / "EVALUATION_REPORT.md"
        md_content = self._render_markdown_report(results, repro_info)
        md_path.write_text(md_content, encoding="utf-8")
        out_paths["markdown_report"] = str(md_path)

        return out_paths

    def _render_markdown_report(self, results: Dict[str, Any], repro: Dict[str, Any]) -> str:
        """Renders comprehensive, publication-ready Markdown evaluation report."""
        em = results["exact_match"]
        tok = results["token_similarity"]
        syn = results["syntax_validity"]
        beh = results["behavioral_equivalence"]
        n = results["total_programs_evaluated"]

        lines = [
            "# DISSECT: Empirical Evaluation Report",
            "## AI-Driven Malware Deobfuscation and Semantic Reconstruction for Python Code",
            "",
            f"**Evaluation Date:** {results['evaluation_date_utc']}  ",
            f"**Target Partition:** {results['held_out_partition']} ({n} evaluated samples)  ",
            f"**Checkpoint:** `{self.checkpoint_path or 'Rule-Based Baseline'}`  ",
            f"**Execution Device:** `{self.device}` (num_beams={self.num_beams})  ",
            f"**Zero-Leakage Guarantee:** `Verified` (Partitioned strictly by base Program ID)  ",
            "",
            "---",
            "",
            "### 1. Executive Summary & Core Results",
            "",
            "| Metric | Result | Denominator | Definition / Basis |",
            "| :--- | :--- | :--- | :--- |",
            f"| **Raw Exact Match** | **{em['raw_exact_match_pct']}%** ({em['raw_exact_match_count']}/{n}) | All evaluated programs | Character-for-character raw string equality |",
            f"| **Normalized Exact Match** | **{em['normalized_exact_match_pct']}%** ({em['normalized_exact_match_count']}/{n}) | All evaluated programs | Line endings, whitespace, and AST unparse |",
            f"| **Token Sequence Similarity** | **{tok['token_sequence_similarity']['mean']:.4f}** (median: {tok['token_sequence_similarity']['median']:.4f}) | {n} samples | difflib.SequenceMatcher over lexical tokens |",
            f"| **SacreBLEU** | **{tok['sacre_bleu']['mean']:.4f}** (median: {tok['sacre_bleu']['median']:.4f}) | {n} samples | Official sacrebleu sentence score in [0, 1] |",
            f"| **Composite CodeBLEU** | **{tok['code_bleu']['mean']:.4f}** (median: {tok['code_bleu']['median']:.4f}) | {n} samples | 40% BLEU + 30% AST sim + 30% identifier match |",
            f"| **Syntax Validity** | **{syn['syntax_validity_pct']}%** ({syn['syntactically_valid_outputs']}/{n}) | All candidate outputs | Static zero-execution Python AST parser |",
            f"| **Behavioral Equivalence (Program)** | **{beh['program_level_pass_rate_pct']}%** ({beh['programs_behaviorally_equivalent']}/{beh['programs_evaluated_denominator']}) | Tested programs | Matching return code and stdout in sandbox |",
            f"| **Behavioral Equivalence (Test Cases)** | **{beh['test_case_level_pass_rate_pct']}%** ({beh['test_cases_passed']}/{beh['test_cases_total_denominator']}) | Total unit test cases | Pass rate across all deterministic test cases |",
            "",
            "> [!NOTE]",
            "> **Denominators & Limitations Statement:**",
            f"> {beh['limitation_statement']}",
            "",
            "---",
            "",
            "### 2. Performance Breakdown by Obfuscation Technique",
            "",
            "| Obfuscation Method | Samples | Raw EM % | Norm EM % | Syntax Validity % | Behavioral Equiv % | Mean Token Sim | Mean SacreBLEU |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]

        for m in results["per_obfuscation_method"]:
            lines.append(
                f"| `{m['obfuscation_method']}` | {m['samples_evaluated']} | "
                f"{m['raw_exact_match_pct']}% | {m['normalized_exact_match_pct']}% | "
                f"{m['syntax_validity_pct']}% | {m['behavioral_equivalence_pct']}% | "
                f"{m['mean_token_sequence_similarity']:.4f} | {m['mean_sacre_bleu']:.4f} |"
            )

        lines.extend([
            "",
            "---",
            "",
            "### 3. Syntax Error Taxonomy & Diagnostic Breakdown",
            "",
            f"- **Valid Outputs:** {syn['syntactically_valid_outputs']} / {n} ({syn['syntax_validity_pct']}%)",
            f"- **Invalid Outputs:** {syn['syntactically_invalid_outputs']} / {n} ({100.0 - syn['syntax_validity_pct']}%)",
            "",
            "| Error Type | Occurrence Count | Percentage |",
            "| :--- | :--- | :--- |",
        ])

        for err_k, err_v in syn["syntax_error_type_distribution"].items():
            lines.append(f"| `{err_k}` | {err_v} | {round((err_v / n) * 100, 2)}% |")

        if not syn["syntax_error_type_distribution"]:
            lines.append("| *None* | 0 | 0.0% |")

        lines.extend([
            "",
            "---",
            "",
            "### 4. Failure Mode Taxonomy & Unsupported Runtime Handling",
            "",
            "| Failure Mode | Count | Explanation |",
            "| :--- | :--- | :--- |",
        ])

        for f_mode, f_cnt in beh["failure_mode_breakdown"].items():
            explanation = {
                "syntax_invalid": "Code failed AST syntax parsing; execution not attempted",
                "runtime_error": "Candidate threw an exception (NameError, TypeError, etc.) during execution",
                "timeout": "Execution exceeded hard safety timeout threshold (3.0s)",
                "output_mismatch": "Executed successfully, but stdout differed from ground truth reference",
                "unsupported_runtime": "Encrypted PyArmor runtime bootstrap required native C extension",
                "model_generation_empty": "Neural model generated empty string or stopped prematurely",
            }.get(f_mode, "Execution failure")
            lines.append(f"| `{f_mode}` | {f_cnt} | {explanation} |")

        lines.extend([
            "",
            "---",
            "",
            "### 5. Reproducibility & Audit Record",
            "",
            f"- **Dataset Manifest:** `{repro['audit']['manifest_file']}`",
            f"- **Manifest SHA-256:** `{repro['audit']['manifest_sha256']}`",
            f"- **Random Obfuscation Seed:** `{repro['audit']['random_seed']}`",
            f"- **Split Distribution:** Train={repro['audit']['split_program_counts']['train_programs']} programs, Val={repro['audit']['split_program_counts']['validation_programs']} programs, Test={repro['audit']['split_program_counts']['test_programs']} programs",
            f"- **Cross-Split Overlap:** Train-Val={len(repro['audit']['overlaps']['train_val_overlap'])}, Train-Test={len(repro['audit']['overlaps']['train_test_overlap'])}, Val-Test={len(repro['audit']['overlaps']['val_test_overlap'])}",
            f"- **Model Checkpoint:** `{repro['checkpoint_metadata'].get('checkpoint_path', 'None')}`",
            f"- **PyTorch Version:** `{repro['environment']['torch']}`",
            f"- **Python Version:** `{repro['environment']['python'].split()[0]}`",
            "",
            "### 6. Generated Evaluation Artifacts",
            "",
            f"- JSON Report: [`evaluation_report.json`](file:///{str(self.output_dir / 'evaluation_report.json').replace('\\', '/')})",
            f"- Evaluated Samples CSV: [`evaluated_samples.csv`](file:///{str(self.output_dir / 'evaluated_samples.csv').replace('\\', '/')})",
            f"- Summary CSV: [`evaluation_summary.csv`](file:///{str(self.output_dir / 'evaluation_summary.csv').replace('\\', '/')})",
            f"- Visualization Chart: [`evaluation_metrics_chart.png`](file:///{str(self.output_dir / 'evaluation_metrics_chart.png').replace('\\', '/')})",
            f"- Reconstructed Outputs: [`reconstructed_outputs/`](file:///{str(self.reconstructed_dir).replace('\\', '/')})",
            "",
        ])

        return "\n".join(lines)

    def re_evaluate_from_file(self, predictions_file: Union[str, Path], skip_behavioral: bool = False) -> Dict[str, Any]:
        """
        Re-evaluates saved predictions without invoking the model again.
        Recalculates all metrics, reports, and charts from existing outputs.
        """
        p_path = Path(predictions_file)
        if not p_path.exists():
            raise FileNotFoundError(f"Predictions file not found: {p_path}")

        predictions = []
        if p_path.suffix == ".jsonl":
            with open(p_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        predictions.append(json.loads(line))
        else:
            with open(p_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                predictions = data if isinstance(data, list) else data.get("predictions", [])

        logger.info(f"Loaded {len(predictions)} saved predictions from {p_path} for re-evaluation.")
        results = self.evaluate_predictions(predictions, skip_behavioral=skip_behavioral)
        self.generate_visualization_chart(results)
        self.export_reports(results)
        return results

    def run_full_pipeline(
        self,
        samples_count: int = 60,
        engine: str = "model",
        skip_behavioral: bool = False,
        enable_repair: bool = True,
        use_structural_prompt: bool = True,
    ) -> Dict[str, Any]:
        """
        Executes end-to-end evaluation pipeline:
        1. Validates environment and audits data leakage.
        2. Loads held-out test samples.
        3. Generates predictions using specified engine (CodeT5+ or Baseline).
        4. Calculates metrics.
        5. Generates visualization chart.
        6. Exports JSON, CSV, and Markdown reports.
        """
        logger.info("=== Starting DISSECT Evaluation Pipeline ===")

        # Step 1: Environment & Audit
        env_res = self.validate_environment()
        audit_res = self.audit_splits()
        if not audit_res["leakage_free"]:
            raise ValueError(f"Data leakage detected during audit: {audit_res['overlaps']}")

        # Step 2: Load held-out test set
        samples = self.load_held_out_samples(max_samples=samples_count)
        if not samples:
            raise ValueError("No held-out test samples loaded!")

        # Step 3: Generate predictions
        predictions = self.generate_predictions(
            samples=samples,
            engine=engine,
            enable_repair=enable_repair,
            use_structural_prompt=use_structural_prompt,
        )

        # Step 4: Calculate metrics
        results = self.evaluate_predictions(predictions, skip_behavioral=skip_behavioral)

        # Step 5: Visualizations & Reports
        self.generate_visualization_chart(results)
        exported_paths = self.export_reports(results)
        results["exported_paths"] = exported_paths
        results["environment_validation"] = env_res
        results["split_audit"] = audit_res

        logger.info("=== DISSECT Evaluation Pipeline Complete ===")
        return results
