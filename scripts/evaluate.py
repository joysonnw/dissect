#!/usr/bin/env python
"""
Command-line script to evaluate unseen test set programs and calculate reconstruction metrics.
Usage: python scripts/evaluate.py [--samples 15]
"""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.evaluation.ablation_runner import AblationRunner


def main():
    parser = argparse.ArgumentParser(description="Evaluate unseen test set code reconstruction.")
    parser.add_argument("--samples", type=int, default=15, help="Number of unseen test samples to benchmark")
    args = parser.parse_args()

    print(f"[*] Running evaluation on held-out Test Set (P086-P100, up to {args.samples} samples)...")
    res = AblationRunner.run_full_ablation(max_samples=args.samples)

    if not res.get("success"):
        print(f"[!] Evaluation failed: {res.get('error')}")
        sys.exit(1)

    print("\n" + "="*80)
    print("UNSEEN CODE RECONSTRUCTION BENCHMARK RESULTS")
    print("="*80)
    header = f"{'Configuration':<30} | {'Samples':<7} | {'Syntax %':<8} | {'CodeBLEU':<8} | {'AST Sim':<8} | {'CFG Sim':<8}"
    print(header)
    print("-" * len(header))

    for cfg in res["configurations_comparison"]:
        c_bleu = cfg.get("mean_code_bleu", cfg.get("code_bleu", 0.0))
        c_ast = cfg.get("mean_ast_similarity", cfg.get("ast_similarity", 0.0))
        c_cfg = cfg.get("mean_cfg_similarity", cfg.get("cfg_similarity", 0.0))
        row = f"{cfg['config_name']:<30} | {cfg['samples_evaluated']:<7} | {cfg['syntax_validity_pct']:<7.1f}% | {c_bleu:<8.4f} | {c_ast:<8.4f} | {c_cfg:<8.4f}"
        print(row)

    print("\n" + "="*80)
    print("PERFORMANCE BY OBFUSCATION METHOD (Configuration E)")
    print("="*80)
    m_header = f"{'Obfuscation Type':<25} | {'Samples':<7} | {'Syntax %':<8} | {'Avg AST Sim':<11} | {'Avg CFG Sim':<11}"
    print(m_header)
    print("-" * len(m_header))
    for m in res["by_obfuscation_method"]:
        m_row = f"{m['obfuscation_type']:<25} | {m['samples']:<7} | {m['syntax_validity_pct']:<7.1f}% | {m['avg_ast_similarity']:<11.3f} | {m['avg_cfg_similarity']:<11.3f}"
        print(m_row)

    print("\n[+] Evaluation completed successfully.")


if __name__ == "__main__":
    main()
