#!/usr/bin/env python
"""
Command-line script to generate the 100 base programs and obfuscated variants.
Usage: python scripts/generate_dataset.py [--seed 42]
"""

import argparse
import sys
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.dataset.generator import DatasetGenerator
from backend.app.dataset.splitter import DatasetSplitter
from backend.app.dataset.validator import DatasetValidator


def main():
    parser = argparse.ArgumentParser(description="Generate DISSECT benchmark dataset.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for obfuscation")
    args = parser.parse_args()

    print(f"[*] Generating 100 base programs and 400 obfuscated samples (seed={args.seed})...")
    gen = DatasetGenerator()
    res = gen.generate_all(seed=args.seed)
    print(f"[+] Generation complete: {res['total_base_programs']} base programs, {res['total_samples']} samples.")

    print("[*] Partitioning dataset by Program ID (P001-P070 Train, P071-P085 Val, P086-P100 Test)...")
    splitter = DatasetSplitter()
    split_res = splitter.split_and_distribute()
    print(f"[+] Splitting complete: {split_res['split_counts']}. Zero-Leakage: {split_res['zero_leakage_verified']}.")

    print("[*] Performing syntax and quality validation...")
    val_res = DatasetValidator.validate_dataset()
    print(f"[+] Quality assessment: {val_res['quality_assessment']} (Syntax Validity: {val_res['syntax_validity_rate_pct']}%)")


if __name__ == "__main__":
    main()
