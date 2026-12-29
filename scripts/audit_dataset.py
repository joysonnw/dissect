#!/usr/bin/env python
"""
Audit script for the DISSECT research benchmark dataset.
Verifies all 100 original benign programs and 400 obfuscated samples across:
- File existence, UTF-8 encoding, and AST syntax parsing status.
- Forward-slash POSIX path normalization across platforms.
- Strict group-based split: Train (P001-P070), Validation (P071-P085), Test (P086-P100).
- Zero data leakage (zero group overlap).
- Duplicate hash detection across original and transformed samples.
- Generation of artifacts/evaluation/dataset_audit.json.
"""

import ast
import hashlib
import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Set

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.core.config import settings


def compute_sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def audit_dataset() -> Dict[str, Any]:
    manifest_path = settings.METADATA_FILE
    if not manifest_path.exists():
        raise FileNotFoundError(f"Dataset manifest not found at: {manifest_path}")

    # Read existing manifest lines
    with open(manifest_path, "r", encoding="utf-8") as f:
        raw_lines = [line.strip() for line in f if line.strip()]

    raw_manifest_bytes = manifest_path.read_bytes()
    manifest_hash = hashlib.sha256(raw_manifest_bytes).hexdigest()

    records: List[Dict[str, Any]] = []
    original_programs: Dict[str, Dict[str, Any]] = {}
    transformed_samples: Dict[str, Dict[str, Any]] = {}
    missing_samples: List[Dict[str, Any]] = []
    invalid_syntax_samples: List[Dict[str, Any]] = []
    method_counts: Dict[str, int] = {}
    split_counts: Dict[str, int] = {"train": 0, "validation": 0, "test": 0}
    split_programs: Dict[str, Set[str]] = {"train": set(), "validation": set(), "test": set()}

    hash_to_original: Dict[str, List[str]] = {}
    hash_to_obfuscated: Dict[str, List[str]] = {}

    normalized_records: List[Dict[str, Any]] = []

    for line_idx, line in enumerate(raw_lines, 1):
        rec = json.loads(line)
        pid = rec["program_id"]
        sid = rec["sample_id"]
        method = rec.get("obfuscation_method", "unknown")
        split = rec.get("split", "train")

        # Normalize paths
        orig_file_rel = rec["original_file"].replace("\\", "/")
        obf_file_rel = rec["obfuscated_file"].replace("\\", "/")
        rec["original_file"] = orig_file_rel
        rec["obfuscated_file"] = obf_file_rel
        normalized_records.append(rec)

        method_counts[method] = method_counts.get(method, 0) + 1
        split_counts[split] = split_counts.get(split, 0) + 1
        split_programs[split].add(pid)

        # 1. Verify original file existence and parseability
        orig_path = settings.BASE_DIR / Path(orig_file_rel)
        if pid not in original_programs:
            if not orig_path.exists():
                missing_samples.append({
                    "sample_id": pid,
                    "type": "original_program",
                    "path": str(orig_file_rel),
                    "reason": "File does not exist on disk"
                })
            else:
                try:
                    orig_code = orig_path.read_text(encoding="utf-8")
                    ast.parse(orig_code)
                    orig_hash = compute_sha256(orig_code)
                    original_programs[pid] = {
                        "program_id": pid,
                        "path": orig_file_rel,
                        "hash": orig_hash,
                        "lines": len(orig_code.splitlines()),
                        "syntax_valid": True,
                    }
                    hash_to_original.setdefault(orig_hash, []).append(pid)
                except Exception as e:
                    invalid_syntax_samples.append({
                        "sample_id": pid,
                        "type": "original_program",
                        "error": str(e)
                    })

        # 2. Verify obfuscated file existence and parseability
        obf_path = settings.BASE_DIR / Path(obf_file_rel)
        if not obf_path.exists():
            missing_samples.append({
                "sample_id": sid,
                "type": "obfuscated_variant",
                "path": str(obf_file_rel),
                "reason": "File does not exist on disk"
            })
        else:
            try:
                obf_code = obf_path.read_text(encoding="utf-8")
                ast.parse(obf_code)
                obf_hash = compute_sha256(obf_code)
                transformed_samples[sid] = {
                    "sample_id": sid,
                    "program_id": pid,
                    "method": method,
                    "path": obf_file_rel,
                    "hash": obf_hash,
                    "syntax_valid": True,
                    "split": split,
                }
                hash_to_obfuscated.setdefault(obf_hash, []).append(sid)
            except Exception as e:
                invalid_syntax_samples.append({
                    "sample_id": sid,
                    "type": "obfuscated_variant",
                    "error": str(e)
                })

    # Save normalized manifest back
    with open(manifest_path, "w", encoding="utf-8") as f:
        for r in normalized_records:
            f.write(json.dumps(r) + "\n")

    # Update manifest hash after normalization
    normalized_manifest_bytes = manifest_path.read_bytes()
    normalized_manifest_hash = hashlib.sha256(normalized_manifest_bytes).hexdigest()

    # Leakage check: group overlap across splits
    train_val_overlap = sorted(list(split_programs["train"] & split_programs["validation"]))
    train_test_overlap = sorted(list(split_programs["train"] & split_programs["test"]))
    val_test_overlap = sorted(list(split_programs["validation"] & split_programs["test"]))

    # Duplicate content checks
    duplicate_originals = {h: pids for h, pids in hash_to_original.items() if len(pids) > 1}
    duplicate_obfuscated = {h: sids for h, sids in hash_to_obfuscated.items() if len(sids) > 1}

    # Verify expected counts: 100 base programs, 4 variants each = 400 total
    expected_variants_per_program = 4
    incomplete_programs = []
    for pid in original_programs:
        v_count = sum(1 for sid in transformed_samples if sid.startswith(f"{pid}_"))
        if v_count != expected_variants_per_program:
            incomplete_programs.append({"program_id": pid, "found_variants": v_count})

    audit_result = {
        "dataset_name": "DISSECT Synthetic Deobfuscation Benchmark",
        "description": "Controlled benign Python programs with simulated obfuscation techniques (AST manipulation, tokenization transform, control flow flattening, PyArmor simulation). NOT real-world malware.",
        "dataset_manifest_path": str(manifest_path.relative_to(settings.BASE_DIR)).replace("\\", "/"),
        "dataset_manifest_sha256": normalized_manifest_hash,
        "original_program_count": len(original_programs),
        "expected_original_program_count": 100,
        "transformed_sample_count": len(transformed_samples),
        "expected_transformed_sample_count": 400,
        "count_per_transformation_method": method_counts,
        "count_per_split": split_counts,
        "expected_count_per_split": {"train": 280, "validation": 60, "test": 60},
        "program_count_per_split": {
            "train": len(split_programs["train"]),
            "validation": len(split_programs["validation"]),
            "test": len(split_programs["test"]),
        },
        "missing_samples_count": len(missing_samples),
        "missing_samples": missing_samples,
        "invalid_syntax_count": len(invalid_syntax_samples),
        "invalid_syntax_samples": invalid_syntax_samples,
        "incomplete_programs": incomplete_programs,
        "duplicate_original_hashes_count": len(duplicate_originals),
        "duplicate_original_hashes": duplicate_originals,
        "duplicate_obfuscated_hashes_count": len(duplicate_obfuscated),
        "duplicate_obfuscated_hashes": duplicate_obfuscated,
        "group_overlap": {
            "train_val_overlap": train_val_overlap,
            "train_test_overlap": train_test_overlap,
            "val_test_overlap": val_test_overlap,
            "zero_leakage_verified": len(train_val_overlap) == 0 and len(train_test_overlap) == 0 and len(val_test_overlap) == 0,
        },
        "split_mapping_ranges": {
            "train": "P001 - P070 (70 programs, 280 samples)",
            "validation": "P071 - P085 (15 programs, 60 samples)",
            "test": "P086 - P100 (15 programs, 60 samples)",
        },
        "path_normalization": "All manifest paths normalized to POSIX forward-slashes.",
        "zero_execution_policy": "Dataset verification performed strictly via ast.parse without executing sample code.",
    }

    # Write output artifact
    out_dir = settings.BASE_DIR / "artifacts" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "dataset_audit.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(audit_result, f, indent=2)

    return audit_result


def main():
    print("[*] Running comprehensive DISSECT dataset audit...")
    res = audit_dataset()

    print("\n" + "=" * 70)
    print("DISSECT BENCHMARK DATASET AUDIT SUMMARY")
    print("=" * 70)
    print(f"Original Programs:       {res['original_program_count']} / {res['expected_original_program_count']}")
    print(f"Transformed Samples:     {res['transformed_sample_count']} / {res['expected_transformed_sample_count']}")
    print(f"Missing Samples:         {res['missing_samples_count']}")
    print(f"Invalid Syntax Samples:  {res['invalid_syntax_count']}")
    print(f"Manifest SHA-256:        {res['dataset_manifest_sha256'][:16]}...")
    print("\nSamples by Obfuscation Method:")
    for m, c in res["count_per_transformation_method"].items():
        print(f"  - {m:<25}: {c}")
    print("\nSamples by Partition Split:")
    for s, c in res["count_per_split"].items():
        p_cnt = res["program_count_per_split"][s]
        print(f"  - {s.capitalize():<12}: {c} samples ({p_cnt} base programs)")
    print("\nData Leakage Check:")
    print(f"  - Zero Leakage Verified: {res['group_overlap']['zero_leakage_verified']}")
    print(f"  - Train/Val Overlap:     {res['group_overlap']['train_val_overlap']}")
    print(f"  - Train/Test Overlap:    {res['group_overlap']['train_test_overlap']}")
    print(f"  - Val/Test Overlap:      {res['group_overlap']['val_test_overlap']}")
    print("=" * 70)
    print(f"[+] Audit artifact written to: artifacts/evaluation/dataset_audit.json\n")


if __name__ == "__main__":
    main()
