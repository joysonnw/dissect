"""
Static obfuscation detection module for Python source code.
Detects 11 distinct obfuscation techniques using AST, lexical, and control-flow signatures.
Strictly adheres to the principle: OBFUSCATION != MALWARE.
Reports neutral, objective findings with explicit confidence levels.
"""

import ast
import re
from typing import Dict, Any, List
from collections import Counter
from backend.app.analysis.lexical_analyzer import calculate_shannon_entropy


class ObfuscationDetector:
    """Analyzes AST and lexical properties to detect obfuscation patterns."""

    @classmethod
    def detect(cls, source_code: str, ast_info: Dict[str, Any], lexical_info: Dict[str, Any]) -> Dict[str, Any]:
        findings: List[Dict[str, Any]] = []
        pattern_scores: Dict[str, float] = {}

        # 1. Identifier Renaming / Mangling
        id_metrics = lexical_info.get("identifier_metrics", {})
        mangled_ratio = id_metrics.get("mangled_ratio", 0.0)
        mangled_count = id_metrics.get("mangled_count", 0)
        avg_entropy = id_metrics.get("average_entropy", 0.0)
        if mangled_count >= 2 and (mangled_ratio > 0.4 or avg_entropy > 3.6):
            score = min(1.0, (mangled_ratio * 0.7) + (avg_entropy / 5.0 * 0.3))
            pattern_scores["identifier_mangling"] = round(score, 3)
            findings.append({
                "pattern": "Identifier Mangling",
                "severity": "high" if score > 0.7 else "medium",
                "confidence": round(score, 2),
                "description": f"Identified high proportion ({round(mangled_ratio*100, 1)}%) of synthetic, random, or high-entropy identifiers (Avg Entropy: {avg_entropy}).",
                "category": "lexical",
            })

        # 2. Dead Code Insertion
        # Check for dummy loops or always-false conditionals (e.g. if False:, while False:, if 0:)
        dead_blocks = 0
        try:
            tree = ast.parse(source_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.If):
                    if isinstance(node.test, ast.Constant) and bool(node.test.value) is False:
                        dead_blocks += 1
                elif isinstance(node, ast.While):
                    if isinstance(node.test, ast.Constant) and bool(node.test.value) is False:
                        dead_blocks += 1
        except Exception:
            pass

        if dead_blocks > 0:
            score = min(1.0, 0.5 + (dead_blocks * 0.15))
            pattern_scores["dead_code_insertion"] = round(score, 3)
            findings.append({
                "pattern": "Dead Code Insertion",
                "severity": "medium",
                "confidence": round(score, 2),
                "description": f"Detected {dead_blocks} statically unreachable branch(es) or inert loops used to artificially inflate code volume.",
                "category": "structural",
            })

        # 3. Control-Flow Complexity & Flattening
        struct_counts = ast_info.get("structural_counts", {})
        cyclomatic = ast_info.get("cyclomatic_complexity", 1)
        total_nodes = ast_info.get("total_nodes", 1)
        complexity_ratio = cyclomatic / max(1, total_nodes / 10)
        if complexity_ratio > 1.8 or cyclomatic > 15:
            score = min(1.0, cyclomatic / 25.0)
            pattern_scores["control_flow_flattening"] = round(score, 3)
            findings.append({
                "pattern": "Control-Flow Complexity / Flattening",
                "severity": "high" if score > 0.7 else "medium",
                "confidence": round(score, 2),
                "description": f"Elevated cyclomatic complexity ({cyclomatic}) relative to program length indicates possible state-machine flattening or opaque predicates.",
                "category": "control_flow",
            })

        # 4. String Encoding (Base64, Hex, Chr Arrays)
        b64_pattern = re.compile(r"(?:b64decode|base64\.b64|decode\(|fromhex|bytes\.fromhex|unhexlify)")
        chr_array_pattern = re.compile(r"\[\s*ord\s*\([^)]+\)|\[\s*\d{2,3}\s*,\s*\d{2,3}\s*,\s*\d{2,3}")
        has_b64 = bool(b64_pattern.search(source_code))
        has_chr = bool(chr_array_pattern.search(source_code))
        str_metrics = lexical_info.get("string_metrics", {})
        encoded_str_count = str_metrics.get("encoded_or_long_count", 0)

        if has_b64 or has_chr or encoded_str_count > 3:
            score = 0.6 + (0.2 if has_b64 else 0.0) + (0.2 if has_chr else 0.0)
            score = min(1.0, score)
            pattern_scores["string_encoding"] = round(score, 3)
            findings.append({
                "pattern": "String Encoding & Obfuscation",
                "severity": "high" if score > 0.8 else "medium",
                "confidence": round(score, 2),
                "description": f"Found explicit decoding signatures (Base64, hex, or ASCII chr-array reconstruction). String constants appear encrypted/encoded.",
                "category": "data_hiding",
            })

        # 5. Literal Transformation & Constant Folding
        # Detect complex arithmetic used in place of numbers: (100 * 2 - 50) etc.
        complex_literals = 0
        try:
            for node in ast.walk(tree):
                if isinstance(node, ast.BinOp) and isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant):
                    complex_literals += 1
        except Exception:
            pass

        if complex_literals > 3:
            score = min(1.0, complex_literals / 8.0)
            pattern_scores["literal_transformation"] = round(score, 3)
            findings.append({
                "pattern": "Literal Transformation",
                "severity": "low",
                "confidence": round(score, 2),
                "description": f"Found {complex_literals} binary operations on constant literals, typical of automated constant obfuscation.",
                "category": "syntactic",
            })

        # 6. Token-Level Transformation / Semicolon Minification
        semicolon_count = source_code.count(";")
        code_lines = lexical_info.get("code_lines", 1)
        if semicolon_count > 5 and (semicolon_count / max(1, code_lines)) > 0.5:
            score = min(1.0, semicolon_count / 15.0)
            pattern_scores["token_minification"] = round(score, 3)
            findings.append({
                "pattern": "Token-Level Minification",
                "severity": "low",
                "confidence": round(score, 2),
                "description": f"Heavy use of semicolons ({semicolon_count}) to compress multi-line Python constructs into single-line statements.",
                "category": "lexical",
            })

        # 7. AST-Level Restructuring & Artificial Nesting
        max_depth = ast_info.get("max_tree_depth", 0)
        if max_depth > 12:
            score = min(1.0, max_depth / 20.0)
            pattern_scores["ast_restructuring"] = round(score, 3)
            findings.append({
                "pattern": "Deep AST Nesting",
                "severity": "medium",
                "confidence": round(score, 2),
                "description": f"Abnormally deep syntax tree (Depth: {max_depth}) suggests recursive wrapper expressions or synthetic expression nests.",
                "category": "structural",
            })

        # 8. Nested Expressions & Lambda Wrapping
        lambda_count = ast_info.get("node_type_frequencies", {}).get("Lambda", 0)
        if lambda_count >= 3:
            score = min(1.0, lambda_count / 6.0)
            pattern_scores["lambda_nesting"] = round(score, 3)
            findings.append({
                "pattern": "Nested Lambda Wrappers",
                "severity": "low",
                "confidence": round(score, 2),
                "description": f"Found {lambda_count} lambda expressions used in non-functional contexts, potentially hiding execution flow.",
                "category": "functional",
            })

        # 9. Unnecessary Proxy Functions
        funcs = ast_info.get("functions", [])
        proxy_funcs = [f for f in funcs if f.get("num_statements", 0) == 1]
        if len(proxy_funcs) >= 3 and len(proxy_funcs) / max(1, len(funcs)) > 0.4:
            score = min(1.0, len(proxy_funcs) / 5.0)
            pattern_scores["proxy_functions"] = round(score, 3)
            findings.append({
                "pattern": "Redundant Proxy Functions",
                "severity": "medium",
                "confidence": round(score, 2),
                "description": f"Detected {len(proxy_funcs)} single-statement wrapper functions designed to fragment call graphs.",
                "category": "structural",
            })

        # 10. Dynamic Evaluation Patterns
        dynamic_calls = []
        top_calls = ast_info.get("top_calls", [])
        for dyn_target in ["exec", "eval", "__import__", "getattr", "setattr"]:
            if dyn_target in top_calls or f"{dyn_target}(" in source_code:
                dynamic_calls.append(dyn_target)

        if dynamic_calls:
            score = min(1.0, 0.6 + 0.15 * len(dynamic_calls))
            pattern_scores["dynamic_evaluation"] = round(score, 3)
            findings.append({
                "pattern": "Dynamic Code Evaluation",
                "severity": "high",
                "confidence": round(score, 2),
                "description": f"Static detection of dynamic runtime hooks: {', '.join(dynamic_calls)}. Often used for second-stage payload staging.",
                "category": "runtime_hook",
            })

        # 11. PyArmor-like Runtime Signatures
        pyarmor_indicators = [
            "__pyarmor__",
            "pytransform",
            "__armor_wrap__",
            "protected by PyArmor",
            "pyarmor_runtime",
        ]
        has_pyarmor = any(sig in source_code for sig in pyarmor_indicators)
        if has_pyarmor:
            pattern_scores["pyarmor_signature"] = 0.95
            findings.append({
                "pattern": "PyArmor / Bytecode Packer Signature",
                "severity": "high",
                "confidence": 0.95,
                "description": "Detected PyArmor or binary packer runtime markers and bootstrap loader routines.",
                "category": "packer",
            })

        # Aggregate overall obfuscation score
        if pattern_scores:
            overall_score = round(sum(pattern_scores.values()) / max(1, len(pattern_scores)) * 1.15, 3)
            overall_score = min(1.0, overall_score)
        else:
            overall_score = 0.05  # baseline benign noise

        is_obfuscated = overall_score >= 0.35

        techniques = []
        for f in findings:
            techniques.append({
                "name": f.get("pattern", "unknown").lower().replace(" ", "_").replace("/", "_"),
                "pattern": f.get("pattern"),
                "evidence": [f.get("description", "")],
                "confidence": f.get("confidence", 0.5),
                "severity": f.get("severity", "medium"),
                "category": f.get("category", "general"),
            })

        return {
            "obfuscation_detected": is_obfuscated,
            "is_obfuscated": is_obfuscated,
            "confidence": round(overall_score, 2),
            "overall_obfuscation_score": overall_score,
            "confidence_assessment": "High" if overall_score > 0.65 else ("Medium" if overall_score > 0.35 else "Low"),
            "detected_patterns_count": len(findings),
            "techniques": techniques,
            "pattern_scores": pattern_scores,
            "detailed_findings": findings,
            "safety_note": "DISSECT strictly evaluates obfuscation patterns. Obfuscation detection does NOT imply malicious software intent."
        }
