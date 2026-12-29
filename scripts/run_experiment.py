#!/usr/bin/env python
"""
Command-line script to run comparative ablation experiments across all 5 configurations.
Usage: python scripts/run_experiment.py [--smoke-test]
"""

import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.evaluation.ablation_runner import AblationRunner


def main():
    parser = argparse.ArgumentParser(description="Run DISSECT comparative ablation experiments.")
    parser.add_argument("--smoke-test", action="store_true", help="Run quick 4-sample smoke test")
    parser.add_argument("--output-json", type=str, default="reports/ablation_results.json", help="Path to save experiment JSON")
    args = parser.parse_args()

    max_samples = 4 if args.smoke_test else 20
    print(f"[*] Running 5-Stage Ablation Experiment (Smoke test: {args.smoke_test}, Samples: {max_samples})...")
    res = AblationRunner.run_full_ablation(max_samples=max_samples)

    if not res.get("success"):
        print(f"[!] Experiment run error: {res.get('error')}")
        sys.exit(1)

    out_file = BASE_DIR / args.output_json
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)

    print(f"[+] Experiment completed and saved to {out_file}.")
    print(f"[+] Analyzed {res['total_test_samples']} test samples across 5 structural configurations.")


if __name__ == "__main__":
    main()
