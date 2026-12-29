#!/usr/bin/env python
"""
Command-line script to validate dataset syntax and check for data leakage.
Usage: python scripts/validate_dataset.py
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.dataset.validator import DatasetValidator
from backend.app.dataset.splitter import DatasetSplitter


def main():
    print("[*] Validating dataset syntax and integrity...")
    val_res = DatasetValidator.validate_dataset()
    if not val_res.get("success"):
        print(f"[!] Validation failed: {val_res.get('error')}")
        sys.exit(1)

    print(f"[+] Total Samples: {val_res['total_samples']}")
    print(f"[+] Valid Syntax Samples: {val_res['valid_samples']} ({val_res['syntax_validity_rate_pct']}%)")
    print(f"[+] Quality Rating: {val_res['quality_assessment']}")

    print("\n[*] Obfuscation Method Breakdown:")
    for method, counts in val_res["method_breakdown"].items():
        print(f"    - {method:20s}: {counts['valid']}/{counts['total']} valid")

    print("\n[*] Re-verifying zero data leakage by program ID...")
    splitter = DatasetSplitter()
    split_res = splitter.split_and_distribute()
    if split_res["zero_leakage_verified"]:
        print("[+] ZERO DATA LEAKAGE CONFIRMED: Partition sets are strictly disjoint.")
    else:
        print("[!] LEAKAGE DETECTED!")
        sys.exit(1)


if __name__ == "__main__":
    main()
