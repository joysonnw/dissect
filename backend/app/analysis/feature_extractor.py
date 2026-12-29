"""
Static Feature Extractor for DISSECT.
Synthesizes deterministic numerical feature vectors and structured evidence items
from parsed program representations, lexical tokens, and AST structures.
"""

from typing import Dict, Any, List, Optional


class FeatureExtractor:
    """Extracts machine learning feature vectors and concrete evidence items from parsed programs."""

    @classmethod
    def extract_features(cls, parsed_program: Dict[str, Any], obfuscation_info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extracts numerical feature vector and detailed evidence items.
        """
        imports = parsed_program.get("imports", [])
        functions = parsed_program.get("functions", [])
        classes = parsed_program.get("classes", [])
        calls = parsed_program.get("calls", [])
        strings = parsed_program.get("strings", [])
        ctrl = parsed_program.get("control_flow", {})
        dyn_exec = parsed_program.get("dynamic_execution", [])
        file_ops = parsed_program.get("file_operations", [])
        net_ops = parsed_program.get("network_operations", [])
        proc_ops = parsed_program.get("process_operations", [])
        enc_ops = parsed_program.get("encoding_operations", [])
        pers_ops = parsed_program.get("persistence_operations", [])
        disc_ops = parsed_program.get("discovery_operations", [])
        crypto_ops = parsed_program.get("crypto_operations", [])
        destructive_ops = parsed_program.get("destructive_operations", [])
        keylog_ops = parsed_program.get("keylogger_operations", [])
        stealth_ops = [c for c in calls if any(c.get("name", "").endswith(s) or c.get("name") == s for s in ("ShowWindow", "win32gui.ShowWindow", "GetConsoleWindow", "CreateMutex"))]
        lex = parsed_program.get("lexical_metrics", {})
        source_code = parsed_program.get("source_code", "")
        source_lower = source_code.lower()

        # Check for ransom indicators in constants / literals
        ransom_kw = sum(1 for kw in ["ransom", "encrypted your files", "decrypt your files", "payment", "monero", "bitcoin", "wallet", "pay now", "locked up", "penalties"] if kw in source_lower)
        rec_disc = any(c.get("name") in ("os.walk", "os.fwalk", "scandir", "rglob") for c in calls)
        truncation = bool("with open(" in source_lower and ("'wb'" in source_lower or '"wb"' in source_lower) and "pass" in source_lower)

        # 1. Numerical Feature Dictionary
        features = {
            # Size and complexity
            "total_lines": parsed_program.get("total_lines", 0),
            "code_lines": parsed_program.get("code_lines", 0),
            "tokens_count": parsed_program.get("tokens_count", 0),
            "num_imports": len(imports),
            "num_functions": len(functions),
            "num_classes": len(classes),
            "num_calls": len(calls),
            "num_strings": len(strings),
            "cyclomatic_complexity": ctrl.get("cyclomatic_complexity", 1),
            "max_tree_depth": ctrl.get("max_tree_depth", 0),
            "total_ast_nodes": ctrl.get("total_ast_nodes", 0),
            "branches_count": ctrl.get("branches_count", 0),
            "loops_count": ctrl.get("loops_count", 0),
            
            # Operational category counts
            "dynamic_exec_count": len(dyn_exec),
            "file_ops_count": len(file_ops),
            "network_ops_count": len(net_ops),
            "process_ops_count": len(proc_ops),
            "keylogger_ops_count": len(keylog_ops),
            "has_keylogger": len(keylog_ops) > 0,
            "stealth_ops_count": len(stealth_ops),
            "encoding_ops_count": len(enc_ops),
            "persistence_ops_count": len(pers_ops),
            "discovery_ops_count": len(disc_ops),
            "crypto_ops_count": len(crypto_ops),
            "destructive_ops_count": len(destructive_ops) + (1 if truncation else 0),
            "ransom_indicators_count": ransom_kw,
            "recursive_discovery_count": 1 if rec_disc else 0,
            "has_file_encryption": len(crypto_ops) > 0,

            # Lexical and entropy features
            "mangled_id_ratio": lex.get("mangled_ratio", 0.0),
            "avg_identifier_entropy": lex.get("average_identifier_entropy", 0.0),
            "avg_identifier_length": lex.get("average_identifier_length", 0.0),
            "has_b64_candidate": any(s.get("is_base64_candidate") for s in strings),
            "has_hex_candidate": any(s.get("is_hex_candidate") for s in strings),
            "max_string_length": max([s.get("length", 0) for s in strings], default=0),

            # Obfuscation features
            "obfuscation_score": obfuscation_info.get("overall_obfuscation_score", 0.0) if obfuscation_info else 0.0,
            "detected_obfuscation_count": obfuscation_info.get("detected_patterns_count", 0) if obfuscation_info else 0,
        }

        # 2. Granular Evidence Generation
        evidence: List[Dict[str, Any]] = []

        if dyn_exec:
            for item in dyn_exec:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "dynamic_code_execution",
                    "observation": f"Dynamic execution hook '{item.get('name')}' detected",
                    "location": loc,
                    "impact": "high",
                })

        if proc_ops:
            for item in proc_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "process_execution",
                    "observation": f"System command or child process invocation via '{item.get('name')}'",
                    "location": loc,
                    "impact": "high",
                })

        if keylog_ops:
            for item in keylog_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "keystroke_hooking",
                    "observation": f"Keyboard/input hooking API '{item.get('name')}' detected",
                    "location": loc,
                    "impact": "high",
                })

        if stealth_ops:
            for item in stealth_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "defense_evasion",
                    "observation": f"Stealth window/console evasion or mutex control via '{item.get('name')}'",
                    "location": loc,
                    "impact": "medium",
                })

        if pers_ops:
            for item in pers_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "persistence_modification",
                    "observation": f"System persistence modification via '{item.get('name')}'",
                    "location": loc,
                    "impact": "high",
                })

        if net_ops:
            for item in net_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "network_communication",
                    "observation": f"Outbound/inbound network socket or HTTP request via '{item.get('name')}'",
                    "location": loc,
                    "impact": "medium",
                })

        if disc_ops:
            for item in disc_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "system_discovery",
                    "observation": f"Host, environment, or process enumeration via '{item.get('name')}'",
                    "location": loc,
                    "impact": "medium",
                })

        if crypto_ops:
            for item in crypto_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "cryptographic_transformation",
                    "observation": f"Cryptographic operation via '{item.get('name')}'",
                    "location": loc,
                    "impact": "medium",
                })

        if destructive_ops:
            for item in destructive_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "destructive_file_operation",
                    "observation": f"Destructive file operation via '{item.get('name')}'",
                    "location": loc,
                    "impact": "high",
                })

        if enc_ops:
            for item in enc_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "encoding_or_crypto",
                    "observation": f"Data encoding or cryptographic transformation via '{item.get('name')}'",
                    "location": loc,
                    "impact": "low",
                })

        if file_ops:
            for item in file_ops:
                loc = f"line {item.get('lineno')}" if item.get("lineno") else "global scope"
                evidence.append({
                    "feature": "filesystem_access",
                    "observation": f"Local file operations via '{item.get('name')}'",
                    "location": loc,
                    "impact": "low",
                })

        if ransom_kw > 0:
            evidence.append({
                "feature": "ransom_extortion_indicators",
                "observation": f"Detected {ransom_kw} ransom demand and extortion indicator terms in string constants",
                "location": "string literals",
                "impact": "high",
            })

        # Encoded string candidates
        for s in strings:
            if s.get("is_base64_candidate") or s.get("is_hex_candidate") or s.get("length", 0) > 80:
                loc = f"line {s.get('lineno')}" if s.get("lineno") else "string literal"
                enc_type = "Base64" if s.get("is_base64_candidate") else ("Hex" if s.get("is_hex_candidate") else "High-Entropy/Long")
                evidence.append({
                    "feature": "encoded_payload",
                    "observation": f"{enc_type} encoded constant ({s.get('length')} chars, entropy {s.get('entropy')})",
                    "location": loc,
                    "impact": "medium",
                })

        return {
            "feature_vector": features,
            "evidence": evidence,
        }
