"""
Dataset generator orchestrating raw program creation, multi-technique obfuscation,
and JSONL metadata generation for the DISSECT research benchmark.
"""

import ast
import json
import time
from pathlib import Path
from typing import Dict, Any, List
from backend.app.core.config import settings
from backend.app.core.security import compute_sha256
from backend.app.core.logging_config import get_logger
from backend.app.dataset.raw_programs import get_all_raw_programs
from backend.app.dataset.obfuscators import (
    apply_ast_obfuscation,
    apply_tokenize_obfuscation,
    apply_custom_flattening,
    apply_pyarmor_simulation,
)

logger = get_logger("dataset_generator")


class DatasetGenerator:
    """Generates and manages the 100-program research dataset and obfuscated variants."""

    def __init__(self):
        self.raw_dir = settings.RAW_DATASET_DIR
        self.processed_dir = settings.PROCESSED_DATASET_DIR
        self.metadata_file = settings.METADATA_FILE
        self.version = "1.0.0"

    def generate_all(self, seed: int = 42) -> Dict[str, Any]:
        """Generates 100 raw programs and 400 obfuscated variants with full metadata."""
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_file.parent.mkdir(parents=True, exist_ok=True)

        raw_programs = get_all_raw_programs()
        logger.info(f"Loaded {len(raw_programs)} base programs definitions.")

        manifest_records: List[Dict[str, Any]] = []
        obfuscation_methods = [
            ("ast_transform", apply_ast_obfuscation, "medium"),
            ("tokenize_transform", apply_tokenize_obfuscation, "medium"),
            ("custom_flattening", apply_custom_flattening, "high"),
            ("pyarmor_simulation", apply_pyarmor_simulation, "high"),
        ]

        total_samples = 0
        valid_samples = 0

        for pid, domain, source_code in raw_programs:
            # 1. Save Raw Program
            raw_filename = f"{pid}.py"
            raw_path = self.raw_dir / raw_filename
            with open(raw_path, "w", encoding="utf-8") as f:
                f.write(source_code)

            raw_hash = compute_sha256(source_code)
            raw_lines = len(source_code.splitlines())
            try:
                raw_ast = ast.parse(source_code)
                raw_ast_nodes = sum(1 for _ in ast.walk(raw_ast))
                raw_valid = True
            except Exception:
                raw_ast_nodes = 0
                raw_valid = False

            # 2. Generate Obfuscated Variants
            for method_name, obf_func, obf_level in obfuscation_methods:
                sample_id = f"{pid}_{method_name}"
                obf_filename = f"{sample_id}.py"
                obf_path = self.processed_dir / obf_filename

                try:
                    obfuscated_code = obf_func(source_code, seed=seed)
                    with open(obf_path, "w", encoding="utf-8") as f:
                        f.write(obfuscated_code)

                    obf_hash = compute_sha256(obfuscated_code)
                    obf_lines = len(obfuscated_code.splitlines())
                    
                    try:
                        obf_ast = ast.parse(obfuscated_code)
                        obf_ast_nodes = sum(1 for _ in ast.walk(obf_ast))
                        is_syntax_valid = True
                    except Exception:
                        obf_ast_nodes = 0
                        is_syntax_valid = False

                    record = {
                        "sample_id": sample_id,
                        "program_id": pid,
                        "domain": domain,
                        "language": "python",
                        "original_file": raw_path.relative_to(settings.BASE_DIR).as_posix(),
                        "obfuscated_file": obf_path.relative_to(settings.BASE_DIR).as_posix(),
                        "obfuscation_method": method_name,
                        "obfuscation_level": obf_level,
                        "source_hash": raw_hash,
                        "obfuscated_hash": obf_hash,
                        "source_lines": raw_lines,
                        "obfuscated_lines": obf_lines,
                        "ast_node_count_original": raw_ast_nodes,
                        "ast_node_count_obfuscated": obf_ast_nodes,
                        "is_syntax_valid": is_syntax_valid,
                        "generation_timestamp": time.time(),
                        "dataset_version": self.version,
                    }
                    manifest_records.append(record)
                    total_samples += 1
                    if is_syntax_valid:
                        valid_samples += 1
                except Exception as e:
                    logger.error(f"Failed to generate {sample_id}: {e}")

        # Write manifest file in JSON Lines format
        with open(self.metadata_file, "w", encoding="utf-8") as f:
            for rec in manifest_records:
                f.write(json.dumps(rec) + "\n")

        logger.info(f"Dataset generated: {len(raw_programs)} base programs, {total_samples} samples, {valid_samples} valid.")
        return {
            "total_base_programs": len(raw_programs),
            "total_samples": total_samples,
            "valid_syntax_samples": valid_samples,
            "manifest_file": str(self.metadata_file),
            "dataset_version": self.version,
        }
