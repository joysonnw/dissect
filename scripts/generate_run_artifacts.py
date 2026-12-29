"""
Generate run artifacts for DISSECT evaluation suite.
Outputs:
- artifacts/evaluation/environment.json
- artifacts/evaluation/experiment_config.json
- artifacts/evaluation/run_manifest.json
"""

import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path
from typing import Dict, Any

# Ensure project root is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.app.core.config import settings


def get_version(module_name: str) -> str:
    try:
        mod = __import__(module_name)
        return getattr(mod, "__version__", "unknown")
    except ImportError:
        return "not_installed"
    except Exception as e:
        return f"error: {str(e)}"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def generate_environment_json(out_dir: Path):
    import torch

    env_data = {
        "timestamp": time.time(),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": sys.version,
            "python_implementation": platform.python_implementation(),
            "python_executable": sys.executable,
        },
        "hardware": {
            "cpu_logical_cores": os.cpu_count(),
            "cuda_available": torch.cuda.is_available(),
            "cuda_device_count": torch.cuda.device_count() if torch.cuda.is_available() else 0,
            "mps_available": hasattr(torch.backends, "mps") and torch.backends.mps.is_available(),
            "target_device": "cpu",
        },
        "dependencies": {
            "torch": get_version("torch"),
            "transformers": get_version("transformers"),
            "tokenizers": get_version("tokenizers"),
            "scikit-learn": get_version("sklearn"),
            "numpy": get_version("numpy"),
            "sacrebleu": get_version("sacrebleu"),
            "fastapi": get_version("fastapi"),
            "pydantic": get_version("pydantic"),
            "pytest": get_version("pytest"),
            "watchdog": get_version("watchdog"),
            "reportlab": get_version("reportlab"),
            "httpx": get_version("httpx"),
        },
        "security_policy": {
            "zero_execution_production": True,
            "evaluation_sandbox_isolated": True,
            "network_access_blocked_in_sandbox": True,
        }
    }

    out_file = out_dir / "environment.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(env_data, f, indent=2)
    print(f"[+] Wrote environment metadata to {out_file}")


def generate_experiment_config_json(out_dir: Path):
    config_data = {
        "project": "DISSECT: AI-Driven Malware Deobfuscation and Semantic Reconstruction",
        "timestamp": time.time(),
        "zero_execution_invariant": "Enforced. Static analysis pipeline never dynamically executes submitted code, recovered payloads, or decompiled ASTs.",
        "model_configuration": {
            "configured_model": "Salesforce/codet5p-220m",
            "model_type": "AutoModelForSeq2SeqLM (Encoder-Decoder)",
            "tokenizer": "AutoTokenizer (Salesforce/codet5p-220m) with added-tokens compatibility patch",
            "direction": "obfuscated_source_code -> target_original_clean_code",
            "loss_masking": "Ignore index -100 for target pad tokens",
            "optimizer": "AdamW (lr=5e-5, weight_decay=0.01)",
            "gradient_accumulation_steps": 1,
            "smoke_test_hyperparameters": {
                "epochs": 1,
                "batch_size": 2,
                "max_train_samples": 4,
                "max_val_samples": 2,
                "max_source_length": 256,
                "max_target_length": 256,
            },
            "full_training_hyperparameters": {
                "epochs": 5,
                "batch_size": 4,
                "max_train_samples": 280,
                "max_val_samples": 60,
                "max_source_length": 512,
                "max_target_length": 512,
                "estimated_cpu_memory_gb": 8.0,
                "estimated_gpu_vram_gb": 12.0,
            }
        },
        "dataset_configuration": {
            "dataset_root": "ml/data",
            "manifest_file": "ml/data/metadata.jsonl",
            "sample_nature": "100 benign algorithmic Python programs with 4 simulated obfuscation techniques each (400 total samples)",
            "disclaimer": "Benign synthetic samples. Does not establish measured performance against real APT malware campaigns.",
            "obfuscation_techniques": [
                "ast_transform (syntax renaming, dead logic, docstring stripping)",
                "tokenize_transform (hex string encoding, base64 literals)",
                "custom_flattening (dispatch loop, control flow flattening)",
                "pyarmor_simulation (byte-packed payload and dynamic execution wrapper)"
            ],
            "group_split_policy": {
                "train_partition": "P001 - P070 (70 programs, 280 obfuscated variants)",
                "validation_partition": "P071 - P085 (15 programs, 60 obfuscated variants)",
                "test_partition": "P086 - P100 (15 programs, 60 obfuscated variants)",
                "group_overlap": "0 across all splits (strictly isolated by base program identity)"
            }
        },
        "ablation_configurations": [
            {
                "id": "config_a",
                "name": "Transformer Only",
                "components": {"ast_prompt": False, "cfg_prompt": False, "detector": False, "repair": False}
            },
            {
                "id": "config_b",
                "name": "Transformer + AST",
                "components": {"ast_prompt": True, "cfg_prompt": False, "detector": False, "repair": False}
            },
            {
                "id": "config_c",
                "name": "Transformer + CFG",
                "components": {"ast_prompt": False, "cfg_prompt": True, "detector": False, "repair": False}
            },
            {
                "id": "config_d",
                "name": "Transformer + AST + CFG",
                "components": {"ast_prompt": True, "cfg_prompt": True, "detector": False, "repair": False}
            },
            {
                "id": "config_e",
                "name": "Full Proposed Pipeline",
                "components": {"ast_prompt": True, "cfg_prompt": True, "detector": True, "repair": True}
            }
        ],
        "correctness_and_metrics": {
            "syntax_validity": "ast.parse validation",
            "ast_structural_similarity": "Hierarchical 4-factor metric: parent-child transitions (40%), statement flow (30%), node types (20%), tree depth (10%)",
            "cfg_similarity": "Normalized graph node and edge overlap",
            "token_metrics": ["Exact Match", "Token Precision", "Token Recall", "Token F1", "Token BLEU", "CodeBLEU composite"],
            "behavioral_equivalence": "Isolated subprocess sandbox comparing exit codes and stdout on benign test cases (timeout 3.0s, no network)",
            "confidence_scoring": {
                "heuristic_score": "Transparent multi-factor weighted breakdown with exposed evidence and missing feature tracking",
                "calibrated_probability": "Platt Scaling / Logistic Regression fitted exclusively on Validation split (P071-P085) and evaluated on Test split (P086-P100)"
            }
        }
    }

    out_file = out_dir / "experiment_config.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2)
    print(f"[+] Wrote experiment configuration to {out_file}")


def generate_run_manifest_json(out_dir: Path):
    manifest_entries = {}
    total_size = 0

    for f in sorted(out_dir.glob("*")):
        if f.is_file() and f.name != "run_manifest.json":
            file_hash = sha256_file(f)
            file_size = f.stat().st_size
            total_size += file_size
            rel_name = f.name
            manifest_entries[rel_name] = {
                "filename": rel_name,
                "sha256": file_hash,
                "size_bytes": file_size,
                "modified_timestamp": f.stat().st_mtime,
            }

    run_manifest = {
        "manifest_timestamp": time.time(),
        "artifacts_directory": str(out_dir.relative_to(BASE_DIR)).replace("\\", "/"),
        "total_files": len(manifest_entries),
        "total_size_bytes": total_size,
        "files": manifest_entries,
    }

    out_file = out_dir / "run_manifest.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(run_manifest, f, indent=2)
    print(f"[+] Wrote run manifest ({len(manifest_entries)} files) to {out_file}")


def main():
    out_dir = BASE_DIR / "artifacts" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)

    generate_environment_json(out_dir)
    generate_experiment_config_json(out_dir)
    generate_run_manifest_json(out_dir)
    print("[+] All evaluation run artifacts generated successfully.")


if __name__ == "__main__":
    main()
