"""
Comprehensive multi-format report generator for DISSECT.
Generates research-grade reports in JSON, HTML, and PDF (via ReportLab)
encompassing all standard forensic, behavioral, and reconstruction sections.
"""

import json
import time
from pathlib import Path
from typing import Dict, Any, Optional
from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger

logger = get_logger("report_generator")


class ReportGenerator:
    """Generates structured research reports across JSON, HTML, and PDF formats."""

    @classmethod
    def generate_json_report(cls, analysis_data: Dict[str, Any], output_path: Optional[Path] = None) -> str:
        data = {
            "report_title": "DISSECT Forensic Analysis & Reconstruction Report",
            "version": "1.0.0",
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            "analysis_id": analysis_data.get("analysis_id", "ANON"),
            "data": analysis_data,
        }
        content = json.dumps(data, indent=2)
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
        return content

    @classmethod
    def generate_html_report(cls, analysis_data: Dict[str, Any], output_path: Optional[Path] = None) -> str:
        aid = analysis_data.get("analysis_id", "ANON")
        conf = analysis_data.get("confidence_info", {})
        obf = analysis_data.get("obfuscation_info", {})
        rec = analysis_data.get("reconstruction_info", {})
        expl = analysis_data.get("explanation_info", {})
        behav = analysis_data.get("behavior_info", {})
        iocs = analysis_data.get("ioc_info", {}).get("indicators", [])
        threat = analysis_data.get("threat_assessment", {})

        overall_conf = int(conf.get("overall_reconstruction_confidence", 0.0) * 100)
        mode = conf.get("evaluation_mode", "Blind Mode")

        verdict = threat.get("classification", "LIKELY BENIGN")
        threat_subtype = threat.get("threat_subtype", "Standard Program")
        mal_conf = threat.get("maliciousness_confidence", "HIGH")
        behav_conf = threat.get("behavior_confidence", "HIGH")
        obf_conf = threat.get("obfuscation_confidence", "MEDIUM")
        obf_score_pct = int(obf.get("overall_obfuscation_score", threat.get("obfuscation_score", 0.0)) * 100)

        # Verdict Badge Color
        if verdict == "LIKELY MALICIOUS":
            verdict_badge = f'<span class="badge badge-red">{verdict} ({threat_subtype})</span>'
            verdict_card_color = "#f85149"
        elif verdict == "SUSPICIOUS":
            verdict_badge = f'<span class="badge badge-yellow">{verdict} ({threat_subtype})</span>'
            verdict_card_color = "#d29922"
        elif verdict == "INCONCLUSIVE":
            verdict_badge = f'<span class="badge badge-gray">{verdict}</span>'
            verdict_card_color = "#8b949e"
        else:
            verdict_badge = f'<span class="badge badge-green">{verdict}</span>'
            verdict_card_color = "#3fb950"

        detailed_findings = threat.get("detailed_findings", behav.get("detailed_findings", []))
        data_flow = threat.get("data_flow_relationships", behav.get("data_flow_relationships", []))
        analyst_recs = threat.get("analyst_recommendations", [])
        unused_imports = threat.get("unused_imports", behav.get("unused_imports", []))
        exec_flow = threat.get("execution_flow_summary", "")
        potential_impact = threat.get("potential_impact", "")

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>DISSECT Research Report - {aid}</title>
    <style>
        :root {{
            --bg: #0d1117;
            --surface: #161b22;
            --border: #30363d;
            --text: #c9d1d9;
            --accent: #58a6ff;
            --cyan: #39c5bb;
            --success: #3fb950;
            --warning: #d29922;
            --danger: #f85149;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background: var(--bg);
            color: var(--text);
            margin: 0;
            padding: 40px;
            line-height: 1.6;
        }}
        .container {{ max-width: 960px; margin: 0 auto; }}
        .header {{ border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 30px; }}
        h1 {{ color: #fff; margin: 0; font-size: 28px; letter-spacing: -0.5px; }}
        .subtitle {{ color: #8b949e; font-size: 14px; margin-top: 5px; }}
        .badge {{ display: inline-block; padding: 4px 10px; border-radius: 4px; font-size: 12px; font-weight: 700; background: #21262d; border: 1px solid var(--border); }}
        .badge-cyan {{ color: var(--cyan); border-color: rgba(57, 197, 187, 0.4); }}
        .badge-green {{ color: var(--success); border-color: rgba(63, 185, 80, 0.4); }}
        .badge-red {{ color: var(--danger); background: rgba(248, 81, 73, 0.15); border-color: rgba(248, 81, 73, 0.5); }}
        .badge-yellow {{ color: var(--warning); background: rgba(210, 153, 34, 0.15); border-color: rgba(210, 153, 34, 0.5); }}
        .badge-gray {{ color: #8b949e; border-color: #30363d; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }}
        .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 16px; }}
        .card-num {{ font-size: 24px; font-weight: 700; color: #fff; }}
        .card-label {{ font-size: 11px; color: #8b949e; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em; }}
        h2 {{ color: #fff; font-size: 19px; border-bottom: 1px solid var(--border); padding-bottom: 8px; margin-top: 35px; }}
        h3 {{ color: #e6edf3; font-size: 15px; margin-top: 20px; }}
        pre {{ background: #0b0e14; border: 1px solid var(--border); border-radius: 6px; padding: 15px; overflow-x: auto; font-family: Consolas, monospace; font-size: 13px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 15px 0; font-size: 13px; }}
        th, td {{ border: 1px solid var(--border); padding: 10px; text-align: left; vertical-align: top; }}
        th {{ background: #161b22; color: #fff; font-weight: 600; }}
        .disclaimer {{ background: #1c1917; border-left: 4px solid var(--warning); padding: 12px 16px; margin: 25px 0; font-size: 13px; color: #e7e5e4; }}
        .sev-critical {{ color: var(--danger); font-weight: 800; }}
        .sev-high {{ color: #ff7b72; font-weight: 700; }}
        .sev-medium {{ color: var(--warning); font-weight: 600; }}
        .sev-low {{ color: var(--accent); }}
        .callout {{ background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 16px; margin: 15px 0; }}
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <div style="float: right;">
            {verdict_badge}
            <span class="badge badge-cyan" style="margin-left: 6px;">{mode}</span>
        </div>
        <h1>DISSECT FORENSIC ANALYSIS REPORT</h1>
        <div class="subtitle">Evidence-Driven Static Malware Deobfuscation & Threat Triage | ID: {aid}</div>
    </div>

    <div class="disclaimer">
        <strong>SAFETY NOTICE & NON-EXECUTION POLICY:</strong>
        This report was generated entirely through static AST, CFG, and lexical parsing. Input source code was NOT executed. Obfuscation score strictly measures syntax encoding, NOT malicious intent.
    </div>

    <!-- 4 Separated Core Metrics -->
    <div class="grid">
        <div class="card" style="border-left: 4px solid {verdict_card_color};">
            <div class="card-label">Maliciousness Verdict</div>
            <div class="card-num" style="color: {verdict_card_color}; font-size: 20px;">{verdict}</div>
            <div style="font-size: 12px; color: #8b949e; margin-top: 4px;">Confidence: <strong>{mal_conf}</strong></div>
        </div>
        <div class="card">
            <div class="card-label">Obfuscation Score</div>
            <div class="card-num">{obf_score_pct}%</div>
            <div style="font-size: 12px; color: #8b949e; margin-top: 4px;">Obfuscation: <strong>{obf_conf}</strong></div>
        </div>
        <div class="card">
            <div class="card-label">Behavior Confidence</div>
            <div class="card-num" style="color: var(--cyan);">{behav_conf}</div>
            <div style="font-size: 12px; color: #8b949e; margin-top: 4px;">Verified Statically</div>
        </div>
        <div class="card">
            <div class="card-label">Reconstruction Confidence</div>
            <div class="card-num">{overall_conf}%</div>
            <div style="font-size: 12px; color: #8b949e; margin-top: 4px;">Syntax: {"VALID" if rec.get("syntax_valid") else "INVALID"}</div>
        </div>
    </div>

    <h2>1. Executive Threat Summary</h2>
    <div class="callout">
        <div style="font-size: 14px; font-weight: 600; color: #fff; margin-bottom: 6px;">Program Intent Assessment:</div>
        <p style="margin: 0 0 10px 0;">{threat.get("threat_rationale", "No threat rationale available.")}</p>
        {f'<div style="font-size: 13px; color: var(--danger); font-weight: 600;">Potential Impact:</div><p style="margin: 4px 0 0 0; font-size: 13px;">{potential_impact}</p>' if potential_impact else ''}
    </div>

    {f'''<h3>Static Execution-Flow Narrative</h3>
    <p style="font-size: 13px; line-height: 1.6;">{exec_flow}</p>''' if exec_flow else ''}

    <h2>2. Evidence-Backed Behavioral Findings</h2>
    <p style="font-size: 13px; color: #8b949e;">Granular observations extracted statically from AST call graph and code semantics. Each finding attributes the supporting function, source lines, and verification boundaries.</p>
    <table>
        <tr>
            <th width="18%">Behavior</th>
            <th width="8%">Severity</th>
            <th width="20%">Supporting Function & Location</th>
            <th width="20%">Relevant APIs / Artifacts</th>
            <th width="34%">Why It Matters & Forensic Context</th>
        </tr>
        {"".join(f'''<tr>
            <td><strong>{f.get("behavior_name")}</strong><br><span style="font-size: 11px; color: #8b949e;">{f.get("verification_type", "Confirmed (AST)")}</span></td>
            <td><span class="sev-{f.get('severity', 'low').lower()}">{f.get("severity")}</span></td>
            <td><code>{f.get("supporting_function")}</code><br><span style="font-size: 11px; color: #8b949e;">{f.get("source_location")}</span></td>
            <td><code>{", ".join(f.get("relevant_apis", [])) if isinstance(f.get("relevant_apis"), list) else f.get("relevant_apis")}</code></td>
            <td>{f.get("why_it_matters")}<br><span style="font-size: 11px; color: #8b949e;"><em>Alt explanation:</em> {f.get("limitations_and_alternatives", "None")}</span></td>
        </tr>''' for f in detailed_findings) if detailed_findings else '<tr><td colspan="5">No high-severity behavioral findings statically identified.</td></tr>'}
    </table>

    {f'''<h2>3. Data-Flow & Call Relationships</h2>
    <table>
        <tr><th width="25%">Source Operation</th><th width="30%">Target Operation</th><th>Relationship Description</th></tr>
        {"".join(f"""<tr>
            <td><code>{df.get('source')}</code></td>
            <td><code>{df.get('target')}</code></td>
            <td><strong>{df.get('relationship')}</strong>: {df.get('description')}</td>
        </tr>""" for df in data_flow)}
    </table>''' if data_flow else ''}

    {f'''<h2>4. Analyst Recommendations</h2>
    <ul>
        {"".join(f"<li style='margin-bottom: 6px; font-size: 13px;'>{rec_item}</li>" for rec_item in analyst_recs)}
    </ul>''' if analyst_recs else ''}

    {f'''<h2>5. Capabilities vs. Execution (Unused Imports)</h2>
    <p style="font-size: 13px;">The following modules were imported but are <strong>NOT referenced or invoked</strong> in any statement of the analyzed AST. They did NOT contribute to the final maliciousness verdict:</p>
    <ul>
        {"".join(f"<li><code>{u}</code>: Imported library present in header but never invoked in program flow.</li>" for u in unused_imports)}
    </ul>''' if unused_imports else ''}

    <h2>6. Detected Obfuscation Patterns (Independent from Maliciousness)</h2>
    <table>
        <tr><th>Pattern</th><th>Category</th><th>Confidence</th><th>Description</th></tr>
        {"".join(f"<tr><td>{p.get('pattern')}</td><td>{p.get('category')}</td><td>{int(p.get('confidence',0)*100)}%</td><td>{p.get('description')}</td></tr>" for p in obf.get("detailed_findings", [])) if obf.get("detailed_findings") else "<tr><td colspan='4'>No synthetic obfuscation detected.</td></tr>"}
    </table>

    <h2>7. Reconstructed Source Code</h2>
    <pre><code>{rec.get("reconstructed_code", "# No code generated").replace("<", "&lt;").replace(">", "&gt;")}</code></pre>

    <h2>8. Academic Limitations & Reproducibility</h2>
    <p>Reconstruction is conditioned on static token probabilities, AST structure, and deterministic syntax repair. Complex dynamic runtime unpackers or encrypted bytecode payloads require symbolic execution or dynamic traces not present in purely static environments.</p>
</div>
</body>
</html>"""
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html)
        return html

    @classmethod
    def generate_pdf_report(cls, analysis_data: Dict[str, Any], output_path: Path) -> bool:
        """Generates PDF report using ReportLab SimpleDocTemplate."""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Preformatted

            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc = SimpleDocTemplate(str(output_path), pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
            styles = getSampleStyleSheet()

            title_style = ParagraphStyle(
                "TitleStyle",
                parent=styles["Heading1"],
                fontSize=18,
                leading=22,
                textColor=colors.HexColor("#1e293b"),
            )
            sub_style = ParagraphStyle(
                "SubStyle",
                parent=styles["Normal"],
                fontSize=9,
                leading=13,
                textColor=colors.HexColor("#64748b"),
            )
            body_style = ParagraphStyle(
                "BodyStyle",
                parent=styles["Normal"],
                fontSize=8,
                leading=11,
                textColor=colors.HexColor("#334155"),
            )

            story = []
            aid = analysis_data.get("analysis_id", "ANON")
            threat = analysis_data.get("threat_assessment", {})
            obf = analysis_data.get("obfuscation_info", {})
            rec = analysis_data.get("reconstruction_info", {})
            conf = analysis_data.get("confidence_info", {})

            verdict = threat.get("classification", "LIKELY BENIGN")
            threat_subtype = threat.get("threat_subtype", "Standard Program")

            story.append(Paragraph("DISSECT Forensic Analysis & Threat Report", title_style))
            story.append(Paragraph(f"AI-Driven Static Malware Deobfuscation System | Analysis ID: {aid}", sub_style))
            story.append(Spacer(1, 10))

            # Safety notice box
            safety_text = "<b>STRICT SAFETY NOTICE:</b> Code analyzed statically. No execution occurred. Obfuscation score strictly measures code transformation, not maliciousness."
            t_safety = Table([[Paragraph(safety_text, body_style)]], colWidths=[530])
            t_safety.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fef3c7")),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#f59e0b")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(t_safety)
            story.append(Spacer(1, 10))

            # Metric summary table
            summary_data = [
                ["Verdict", "Threat Subtype", "Obfuscation Score", "Behavior Conf."],
                [verdict, threat_subtype, f"{int(obf.get('overall_obfuscation_score', threat.get('obfuscation_score', 0))*100)}%", threat.get("behavior_confidence", "HIGH")],
            ]
            t_sum = Table(summary_data, colWidths=[130, 150, 125, 125])
            t_sum.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]))
            story.append(t_sum)
            story.append(Spacer(1, 12))

            # Threat Intent
            story.append(Paragraph("<b>Program Intent & Assessment</b>", styles["Heading3"]))
            story.append(Paragraph(threat.get("threat_rationale", "No threat rationale available."), body_style))
            story.append(Spacer(1, 10))

            # Behavioral Findings Table
            findings = threat.get("detailed_findings", [])
            if findings:
                story.append(Paragraph("<b>Evidence-Backed Behavioral Findings</b>", styles["Heading3"]))
                f_data = [["Behavior", "Severity", "Function & Location", "Relevant APIs"]]
                for f in findings[:6]:
                    f_data.append([
                        f.get("behavior_name", ""),
                        f.get("severity", ""),
                        f"{f.get('supporting_function', '')} ({f.get('source_location', '')})",
                        ", ".join(f.get("relevant_apis", [])) if isinstance(f.get("relevant_apis"), list) else str(f.get("relevant_apis", ""))[:40],
                    ])
                t_f = Table(f_data, colWidths=[140, 60, 160, 170])
                t_f.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                ]))
                story.append(t_f)
                story.append(Spacer(1, 12))

            # Code preview
            story.append(Paragraph("<b>Reconstructed Code Preview</b>", styles["Heading3"]))
            code_text = rec.get("reconstructed_code", "")[:700]
            story.append(Preformatted(code_text, ParagraphStyle("CodeStyle", fontName="Courier", fontSize=7, leading=9)))

            doc.build(story)
            logger.info(f"Generated PDF report: {output_path}")
            return True
        except Exception as e:
            logger.error(f"PDF report generation failed: {e}")
            return False
