"""
Dynamic MITRE ATT&CK Technique Mapping Engine for DISSECT.
Evaluates observed program behaviors and maps confirmed static evidence
to MITRE ATT&CK Matrix techniques with strict evidence thresholds.
"""

from typing import Dict, Any, List


class ATTCKMapper:
    """Dynamically maps extracted program behaviors and evidence to MITRE ATT&CK techniques."""

    @classmethod
    def map_behaviors(
        cls,
        parsed_program: Dict[str, Any],
        obfuscation_info: Dict[str, Any],
        behavior_info: Dict[str, Any],
        ioc_info: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """
        Synthesizes AST and behavioral indicators to return evidenced ATT&CK mappings.
        """
        mappings: List[Dict[str, Any]] = []

        # 1. T1027: Obfuscated Files or Information (Defense Evasion)
        obf_techniques = obfuscation_info.get("techniques", [])
        if obfuscation_info.get("is_obfuscated") or obfuscation_info.get("overall_obfuscation_score", 0.0) > 0.35:
            ev_list = []
            for t in obf_techniques:
                ev_list.extend(t.get("evidence", []))
            if not ev_list:
                ev_list.append("Static detection of encoded string payloads, identifier mangling, or opaque predicates")
            mappings.append({
                "technique": "T1027",
                "name": "Obfuscated Files or Information",
                "tactic": "Defense Evasion",
                "confidence": round(obfuscation_info.get("overall_obfuscation_score", 0.8), 2),
                "evidence": ev_list[:5],
            })

        # 2. T1140: Deobfuscate/Decode Files or Information (Defense Evasion)
        dyn_exec = parsed_program.get("dynamic_execution", [])
        enc_ops = parsed_program.get("encoding_operations", [])
        if dyn_exec and enc_ops:
            dyn_names = [d.get("name") for d in dyn_exec]
            enc_names = [e.get("name") for e in enc_ops]
            mappings.append({
                "technique": "T1140",
                "name": "Deobfuscate/Decode Files or Information",
                "tactic": "Defense Evasion",
                "confidence": 0.90,
                "evidence": [
                    f"Program decodes payloads using {', '.join(enc_names[:3])} and dynamically executes via {', '.join(dyn_names[:3])}"
                ],
            })

        # 3. T1059.006: Command and Scripting Interpreter: Python (Execution)
        proc_ops = parsed_program.get("process_operations", [])
        if proc_ops:
            proc_ev = [f"Spawns system commands using '{p.get('name')}' at line {p.get('lineno')}" for p in proc_ops]
            mappings.append({
                "technique": "T1059.006",
                "name": "Command and Scripting Interpreter: Python",
                "tactic": "Execution",
                "confidence": 0.92,
                "evidence": proc_ev,
            })

        # 4. T1071.001: Application Layer Protocol: Web Protocols (Command and Control)
        net_ops = parsed_program.get("network_operations", [])
        urls = [i["value"] for i in ioc_info.get("indicators", []) if i.get("indicator_type") == "URL"]
        if net_ops:
            net_ev = [f"Makes network request using '{n.get('name')}' at line {n.get('lineno')}" for n in net_ops]
            if urls:
                net_ev.append(f"Referenced target URI: {urls[0]}")
            mappings.append({
                "technique": "T1071.001",
                "name": "Application Layer Protocol: Web Protocols",
                "tactic": "Command and Control",
                "confidence": 0.88,
                "evidence": net_ev,
            })

        # 5. T1082: System Information Discovery (Discovery)
        disc_ops = parsed_program.get("discovery_operations", [])
        if disc_ops:
            disc_ev = [f"Queries system/host metadata via '{d.get('name')}' at line {d.get('lineno')}" for d in disc_ops]
            mappings.append({
                "technique": "T1082",
                "name": "System Information Discovery",
                "tactic": "Discovery",
                "confidence": 0.85,
                "evidence": disc_ev,
            })

        # 6. T1547.001: Boot or Logon Autostart Execution: Registry Run Keys (Persistence)
        pers_ops = parsed_program.get("persistence_operations", [])
        if pers_ops:
            pers_ev = [f"Modifies system startup / registry persistence via '{p.get('name')}' at line {p.get('lineno')}" for p in pers_ops]
            mappings.append({
                "technique": "T1547.001",
                "name": "Boot or Logon Autostart Execution: Registry Run Keys",
                "tactic": "Persistence",
                "confidence": 0.95,
                "evidence": pers_ev,
            })

        # 7. T1083: File and Directory Discovery (Discovery)
        file_disc = [c for c in parsed_program.get("calls", []) if any(sig in c.get("name", "") for sig in ("listdir", "walk", "glob", "scandir"))]
        if file_disc:
            mappings.append({
                "technique": "T1083",
                "name": "File and Directory Discovery",
                "tactic": "Discovery",
                "confidence": 0.82,
                "evidence": [f"Enumerates local filesystem directories using '{f.get('name')}'" for f in file_disc],
            })

        # 8. T1486: Data Encrypted for Impact (Impact)
        has_file_enc = behavior_info.get("has_file_encryption", False) or any("encrypt" in str(c.get("call")) for c in behavior_info.get("crypto_operations", []))
        if has_file_enc and (behavior_info.get("has_destructive_ops") or behavior_info.get("has_ransom_notes")):
            enc_ev = ["Encrypts target file contents using symmetric cryptographic ciphers (e.g. AES-CBC)"]
            if behavior_info.get("has_extension_targeting"):
                enc_ev.append("Modifies file extensions to custom ransom markers")
            mappings.append({
                "technique": "T1486",
                "name": "Data Encrypted for Impact",
                "tactic": "Impact",
                "confidence": 0.95,
                "evidence": enc_ev,
            })

        # 9. T1485: Data Destruction (Impact)
        if behavior_info.get("has_destructive_ops"):
            destruct_ev = ["Overwrites original file contents (truncation to zero bytes) and deletes original file entries via os.remove"]
            mappings.append({
                "technique": "T1485",
                "name": "Data Destruction",
                "tactic": "Impact",
                "confidence": 0.92,
                "evidence": destruct_ev,
            })

        # 10. T1056.001: Input Capture: Keylogging (Collection / Credential Access)
        keylog_ops = parsed_program.get("keylogger_operations", []) or behavior_info.get("keylogger_operations", [])
        if keylog_ops:
            key_ev = [f"Hooks keyboard input events via '{k.get('name') or k.get('call')}' at line {k.get('lineno', 1)}" for k in keylog_ops]
            mappings.append({
                "technique": "T1056.001",
                "name": "Input Capture: Keylogging",
                "tactic": "Credential Access",
                "confidence": 0.98,
                "evidence": key_ev,
            })

        # 11. T1564.003: Hide Artifacts: Hidden Window (Defense Evasion)
        stealth_ops = behavior_info.get("stealth_operations", [])
        if stealth_ops:
            st_ev = [f"Conceals console or window visibility via '{s.get('call')}' at line {s.get('lineno', 1)}" for s in stealth_ops]
            mappings.append({
                "technique": "T1564.003",
                "name": "Hide Artifacts: Hidden Window",
                "tactic": "Defense Evasion",
                "confidence": 0.94,
                "evidence": st_ev,
            })

        # 12. T1048: Exfiltration Over Alternative Protocol (Exfiltration)
        alt_exfil = [c for c in parsed_program.get("calls", []) if any(p in c.get("name", "") for p in ("smtplib", "ftplib", "SMTP", "FTP", "urllib2"))]
        if alt_exfil:
            exfil_ev = [f"Transmits harvested data over alternative network protocols via '{c.get('name')}'" for c in alt_exfil]
            mappings.append({
                "technique": "T1048",
                "name": "Exfiltration Over Alternative Protocol",
                "tactic": "Exfiltration",
                "confidence": 0.90,
                "evidence": exfil_ev[:4],
            })

        return mappings
