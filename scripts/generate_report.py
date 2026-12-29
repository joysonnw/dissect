#!/usr/bin/env python
"""
Command-line script to generate HTML, JSON, or PDF forensic reports for any Python file.
Usage: python scripts/generate_report.py --input-file sample.py [--format all|pdf|html|json]
"""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.app.services.pipeline_service import PipelineService
from backend.app.reports.report_generator import ReportGenerator


def main():
    parser = argparse.ArgumentParser(description="Generate DISSECT forensic and reconstruction reports.")
    parser.add_argument("--input-file", type=str, required=True, help="Path to obfuscated Python file")
    parser.add_argument("--reference-file", type=str, default=None, help="Optional clean reference file")
    parser.add_argument("--format", choices=["all", "pdf", "html", "json"], default="all", help="Output report format")
    parser.add_argument("--out-dir", type=str, default="reports/cli_generated", help="Output directory")
    args = parser.parse_args()

    in_path = Path(args.input_file)
    if not in_path.exists():
        print(f"[!] Error: File not found: {in_path}")
        sys.exit(1)

    with open(in_path, "r", encoding="utf-8") as f:
        source_code = f.read()

    ref_code = None
    if args.reference_file:
        ref_path = Path(args.reference_file)
        if ref_path.exists():
            with open(ref_path, "r", encoding="utf-8") as rf:
                ref_code = rf.read()

    print(f"[*] Running 11-stage static pipeline on {in_path.name}...")
    result = PipelineService.execute_analysis(
        source_code=source_code,
        filename=in_path.name,
        reference_code=ref_code,
    )

    aid = result["analysis_id"]
    out_dir = BASE_DIR / args.out_dir / aid
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.format in ["all", "json"]:
        p = out_dir / "report.json"
        ReportGenerator.generate_json_report(result, p)
        print(f"[+] JSON report: {p}")

    if args.format in ["all", "html"]:
        p = out_dir / "report.html"
        ReportGenerator.generate_html_report(result, p)
        print(f"[+] HTML report: {p}")

    if args.format in ["all", "pdf"]:
        p = out_dir / "report.pdf"
        ReportGenerator.generate_pdf_report(result, p)
        print(f"[+] PDF report:  {p}")

    print(f"\n[+] Report generation complete. Reconstruction Confidence: {result['confidence_info']['confidence_percentage']}%")


if __name__ == "__main__":
    main()
