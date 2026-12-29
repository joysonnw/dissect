#!/usr/bin/env python
"""
Command-line script to execute genuine model fine-tuning on Salesforce/codet5p-220m.
Usage:
  python scripts/train.py --smoke-test
  python scripts/train.py [--epochs 1] [--batch-size 2] [--samples 10]
"""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.training.trainer import ModelTrainer


def main():
    parser = argparse.ArgumentParser(description="Execute DISSECT genuine fine-tuning run.")
    parser.add_argument("--smoke-test", action="store_true", help="Run quick 2-sample CPU smoke test")
    parser.add_argument("--epochs", type=int, default=1, help="Number of training epochs")
    parser.add_argument("--batch-size", type=int, default=1, help="Batch size")
    parser.add_argument("--grad-accum", type=int, default=2, help="Gradient accumulation steps")
    parser.add_argument("--lr", type=float, default=5e-5, help="Learning rate")
    parser.add_argument("--samples", type=int, default=4, help="Number of training samples")
    parser.add_argument("--val-samples", type=int, default=2, help="Number of validation samples")
    args = parser.parse_args()

    print(f"[*] Starting genuine training run (Smoke test: {args.smoke_test}, Samples: {args.samples}, Epochs: {args.epochs})...")
    trainer = ModelTrainer()
    res = trainer.train(
        epochs=args.epochs,
        batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        max_samples=args.samples,
        max_val_samples=args.val_samples,
        smoke_test=args.smoke_test,
    )

    if res.get("success"):
        s = res["summary"]
        print("\n" + "=" * 70)
        print("GENUINE FINE-TUNING EXECUTION SUMMARY")
        print("=" * 70)
        print(f"Run ID:                    {s['run_id']}")
        print(f"Model:                     {s['base_model']}")
        print(f"Device:                    {s['device']}")
        print(f"Train Samples Evaluated:   {s['train_samples_count']}")
        print(f"Validation Samples:        {s['val_samples_count']}")
        print(f"Final Training Loss:       {s['final_train_loss']}")
        print(f"Final Validation Loss:     {s['final_val_loss']}")
        print(f"Validation Exact Match:    {s['history'][-1]['val_exact_match'] if s['history'] else 'N/A'}")
        print(f"Validation Token F1:       {s['history'][-1]['val_token_f1'] if s['history'] else 'N/A'}")
        print(f"Validation BLEU:           {s['final_val_bleu']}")
        print(f"Validation AST Similarity: {s['final_val_ast_similarity']}")
        print(f"Checkpoint Saved To:       {s['checkpoint_path']}")
        print(f"Total Runtime:             {s['total_runtime_seconds']}s")
        print("=" * 70 + "\n")
    else:
        print(f"[!] Training failed honestly: {res.get('error')}")
        sys.exit(1)


if __name__ == "__main__":
    main()
