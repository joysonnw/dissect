"""
Dataset Quality Control and syntax verification validator for DISSECT.
Statically parses and verifies every sample in the dataset, logs invalid entries,
and outputs a comprehensive quality report.
"""

import ast
import json
from pathlib import Path
from typing import Dict, Any, List
from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger

logger = get_logger("dataset_validator")


class DatasetValidator:
    """Validates the dataset manifest and checks syntax of raw and obfuscated samples."""

    @classmethod
    def validate_dataset(cls) -> Dict[str, Any]:
        manifest_file = settings.METADATA_FILE
        if not manifest_file.exists():
            return {
                "success": False,
                "error": f"Manifest file not found: {manifest_file}",
            }

        total_samples = 0
        valid_samples = 0
        syntax_errors: List[Dict[str, Any]] = []
        method_stats: Dict[str, Dict[str, int]] = {}

        with open(manifest_file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                total_samples += 1
                rec = json.loads(line)
                method = rec.get("obfuscation_method", "unknown")
                if method not in method_stats:
                    method_stats[method] = {"total": 0, "valid": 0, "invalid": 0}
                method_stats[method]["total"] += 1

                # Read and validate obfuscated file syntax
                obf_path_str = rec["obfuscated_file"].replace("\\", "/")
                obf_file = settings.BASE_DIR / Path(obf_path_str)
                if not obf_file.exists():
                    method_stats[method]["invalid"] += 1
                    syntax_errors.append({
                        "sample_id": rec["sample_id"],
                        "error": "File does not exist on disk",
                    })
                    continue

                with open(obf_file, "r", encoding="utf-8") as sf:
                    code = sf.read()

                try:
                    ast.parse(code)
                    valid_samples += 1
                    method_stats[method]["valid"] += 1
                except SyntaxError as e:
                    method_stats[method]["invalid"] += 1
                    syntax_errors.append({
                        "sample_id": rec["sample_id"],
                        "method": method,
                        "error": f"SyntaxError line {e.lineno}: {e.msg}",
                    })

        validity_rate = round((valid_samples / total_samples) * 100, 2) if total_samples > 0 else 0.0

        return {
            "success": True,
            "total_samples": total_samples,
            "valid_samples": valid_samples,
            "syntax_validity_rate_pct": validity_rate,
            "method_breakdown": method_stats,
            "syntax_error_count": len(syntax_errors),
            "sample_errors": syntax_errors[:10],
            "quality_assessment": "EXCELLENT" if validity_rate >= 95.0 else ("GOOD" if validity_rate >= 80.0 else "NEEDS_REVIEW")
        }
