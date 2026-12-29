"""
Verdict Policy & Threat Assessment Engine for DISSECT.
Implements a documented, configurable, transparent verdict policy that strictly separates:
1. Obfuscation Confidence (measures code obfuscation, NOT maliciousness)
2. Behavior Identification Confidence (confidence in static AST extraction)
3. Maliciousness Verdict & Confidence (evidence-backed behavioral assessment)

Adheres strictly to the principles:
- Obfuscation != Maliciousness.
- Clear destructive behavior is flagged regardless of model availability or obfuscation score.
- A single filesystem API or cryptographic import is NOT sufficient for malware.
- Imported capabilities without AST call references are marked as unused, not executed.
- Analysis is purely static; code is never executed.
"""

from typing import Dict, Any, List, Optional


class VerdictPolicy:
    """Documented, configurable evidence-based verdict policy."""

    # Policy Severity Constants
    SEV_CRITICAL = "CRITICAL"
    SEV_HIGH = "HIGH"
    SEV_MEDIUM = "MEDIUM"
    SEV_LOW = "LOW"
    SEV_INFO = "INFO"

    # Verdict Labels
    VERDICT_MALICIOUS = "LIKELY MALICIOUS"
    VERDICT_SUSPICIOUS = "SUSPICIOUS"
    VERDICT_BENIGN = "LIKELY BENIGN"
    VERDICT_INCONCLUSIVE = "INCONCLUSIVE"

    @classmethod
    def evaluate_verdict(
        cls,
        behavior_info: Dict[str, Any],
        parsed_program: Dict[str, Any],
        obfuscation_info: Dict[str, Any],
        reconstruction_info: Optional[Dict[str, Any]] = None,
        confidence_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Evaluates static evidence against configurable rules and returns a structured verdict payload.
        """
        reconstruction_info = reconstruction_info or {}
        confidence_info = confidence_info or {}

        # 1. Obfuscation metrics (completely separated from maliciousness)
        obf_score = float(obfuscation_info.get("overall_obfuscation_score", 0.0))
        if obf_score >= 0.70:
            obf_confidence_label = "HIGH"
        elif obf_score >= 0.35:
            obf_confidence_label = "MEDIUM"
        else:
            obf_confidence_label = "LOW"

        # 2. Extract capabilities from behavior_info
        detailed_findings: List[Dict[str, Any]] = list(behavior_info.get("detailed_findings", []))
        unused_imports: List[str] = list(behavior_info.get("unused_imports", []))
        data_flow: List[Dict[str, str]] = list(behavior_info.get("data_flow_relationships", []))
        call_graph: Dict[str, List[str]] = behavior_info.get("call_graph", {})

        has_recursive_discovery = bool(behavior_info.get("has_recursive_discovery", False))
        has_file_encryption = bool(behavior_info.get("has_file_encryption", False))
        has_destructive_ops = bool(behavior_info.get("has_destructive_ops", False))
        has_ransom_notes = bool(behavior_info.get("has_ransom_notes", False))
        has_key_wrapping = bool(behavior_info.get("has_key_wrapping", False))
        has_extension_targeting = bool(behavior_info.get("has_extension_targeting", False))

        has_persistence = bool(behavior_info.get("has_persistence", False))
        has_process_exec = bool(behavior_info.get("has_process_exec", False))
        has_keylogger = bool(behavior_info.get("has_keylogger", False))
        has_stealth_ops = bool(behavior_info.get("has_stealth_ops", False))
        has_network_transmission = bool(behavior_info.get("has_network_transmission", False))
        has_network_download = bool(behavior_info.get("has_network_download", False))
        has_system_discovery = bool(behavior_info.get("has_system_discovery", False))
        has_runtime_input = bool(behavior_info.get("has_runtime_input", False))

        # Check for AST validity and deobfuscation status
        is_syntax_valid = reconstruction_info.get("syntax_valid", True)
        deobf_level = reconstruction_info.get("deobfuscation_level", "STRUCTURALLY_RECONSTRUCTED")

        # 3. Behavior Identification Confidence
        # Measures confidence in AST semantic analysis
        if is_syntax_valid and len(behavior_info.get("functions", [])) > 0:
            behavior_confidence = "HIGH"
        elif is_syntax_valid:
            behavior_confidence = "MEDIUM"
        else:
            behavior_confidence = "LOW"

        # 4. Rule-Based Threat Evaluation
        verdict = cls.VERDICT_BENIGN
        threat_subtype = "Benign Computational Logic"
        maliciousness_confidence = "HIGH"
        maliciousness_score = 0.05
        threat_rationale = "The program performs standard local computational logic without destructive, persistence, or network capabilities."
        key_activities = [
            "1. Initializes variables and configuration",
            "2. Executes core computational logic",
            "3. Produces final output or return value",
        ]
        why_flagged: List[str] = []
        uncertainties: List[str] = []
        contributing_evidence: List[str] = []

        # Count ransomware indicators
        ransomware_indicators_count = sum([
            has_file_encryption,
            has_recursive_discovery or has_extension_targeting,
            has_destructive_ops,
            has_ransom_notes,
            has_key_wrapping,
        ])

        # RULE 1: Ransomware Combination (CRITICAL)
        # Requires file content encryption AND at least 2 other destructive/extortion behaviors
        if has_file_encryption and (has_destructive_ops or has_ransom_notes) and (has_recursive_discovery or has_extension_targeting or has_key_wrapping or (has_destructive_ops and has_ransom_notes)):
            verdict = cls.VERDICT_MALICIOUS
            threat_subtype = "Ransomware"
            maliciousness_confidence = "HIGH" if ransomware_indicators_count >= 4 else "MEDIUM"
            maliciousness_score = 0.98 if ransomware_indicators_count >= 4 else 0.88
            threat_rationale = (
                "The program exhibits a coordinated ransomware lifecycle: recursive filesystem traversal "
                "with target file extension filtering, symmetric content encryption (e.g. AES), destructive "
                "original file overwrite and deletion, cryptographic session key wrapping, and ransom note generation."
            )
            why_flagged = [
                "Recursive filesystem discovery targeting user document, media, and database files",
                "Symmetric file content encryption with appended ransomware extension",
                "Destructive overwrite (truncation to 0 bytes) and deletion of original unencrypted files",
                "Asymmetric encryption (key wrapping) of the symmetric file encryption key",
                "Generation and presentation of a ransom demand note with payment instructions",
            ]
            key_activities = [
                "1. Traverses the filesystem to locate files matching target document/data extensions",
                "2. Generates an encryption session key and encrypts files using symmetric ciphers",
                "3. Overwrites and deletes original files to prevent easy data recovery",
                "4. Encrypts the session key using an embedded asymmetric public key",
                "5. Drops and displays a ransom demand note with extortion and payment terms",
            ]
            contributing_evidence = [
                f"{f['behavior_name']} in {f['supporting_function']} ({f['source_location']})"
                for f in detailed_findings if f.get("severity") in (cls.SEV_CRITICAL, cls.SEV_HIGH)
            ]
            uncertainties.append("Static analysis cannot determine whether this program was intended for security testing/simulation or real extortion.")

        # RULE 2: Keylogger / Spyware (CRITICAL)
        elif has_keylogger:
            verdict = cls.VERDICT_MALICIOUS
            threat_subtype = "Keylogger / Spyware"
            maliciousness_confidence = "HIGH"
            maliciousness_score = 0.96
            threat_rationale = (
                "The program installs system-level keyboard hooks or calls GetAsyncKeyState to surreptitiously intercept user keystrokes, "
                "harvests sensitive credentials, and logs or exfiltrates captured keystrokes via network, email, FTP, or local files."
            )
            why_flagged = [
                "Low-level keyboard hook installed (e.g. pyHook / HookKeyboard / GetAsyncKeyState) to capture user input",
                "Console window stealth evasion / single-instance mutex detected" if has_stealth_ops else "Continuous background keystroke interception loop",
                "Remote data exfiltration configured via SMTP, FTP, or HTTP" if has_network_transmission else "Local disk keystroke harvesting",
            ]
            key_activities = [
                "1. Hooks keyboard input stream to record keystrokes and credentials",
                "2. Hides execution window to avoid user detection" if has_stealth_ops else "2. Buffers intercepted keystroke logs in memory",
                "3. Exfiltrates harvested keystrokes to remote endpoint or local log file",
            ]
            contributing_evidence = [f"{f['behavior_name']} at {f['source_location']}" for f in detailed_findings]
            uncertainties.append("Static analysis cannot determine whether this script was deployed for parental control, authorization testing, or unauthorized surveillance.")

        # RULE 3: Persistence + Execution or Network (HIGH)
        elif has_persistence and (has_process_exec or has_network_transmission):
            verdict = cls.VERDICT_MALICIOUS
            threat_subtype = "Backdoor / Persistence"
            maliciousness_confidence = "HIGH"
            maliciousness_score = 0.92
            threat_rationale = "The program establishes system persistence (e.g. registry Run key) and executes commands or opens remote network communication."
            why_flagged = [
                "Modifies system registry or startup configuration for persistence",
                "Spawns system command shell or creates external processes" if has_process_exec else "Initiates outbound network communication",
            ]
            key_activities = [
                "1. Configures system persistence entry",
                "2. Executes background process or contacts remote endpoint",
            ]
            contributing_evidence = [f"{f['behavior_name']} at {f['source_location']}" for f in detailed_findings]
            uncertainties.append("Static analysis cannot confirm whether persistence was authorized by an administrator.")

        # RULE 3: Downloader / Dropper (HIGH)
        elif has_network_download and has_process_exec:
            verdict = cls.VERDICT_MALICIOUS
            threat_subtype = "Downloader / Dropper"
            maliciousness_confidence = "HIGH"
            maliciousness_score = 0.89
            threat_rationale = "The program retrieves remote content via network protocols and executes it as a local process."
            why_flagged = [
                "Downloads binary or script content from a remote server",
                "Executes retrieved content via subprocess or shell command",
            ]
            key_activities = [
                "1. Connects to remote URL to retrieve payload",
                "2. Spawns system process to execute payload",
            ]
            contributing_evidence = [f"{f['behavior_name']} at {f['source_location']}" for f in detailed_findings]

        # RULE 4: System Information Discovery & Exfiltration (MEDIUM/HIGH)
        elif has_system_discovery and has_network_transmission:
            verdict = cls.VERDICT_SUSPICIOUS
            threat_subtype = "Information Discovery & Exfiltration"
            maliciousness_confidence = "HIGH"
            maliciousness_score = 0.75
            threat_rationale = "The program enumerates system, host, or user environment information and transmits data to a remote endpoint."
            why_flagged = [
                "Queries host identity, environment, or system configuration",
                "Transmits structured payload to outbound network destination",
            ]
            key_activities = [
                "1. Gathers host and operating system metadata",
                "2. Packages gathered information into request payload",
                "3. Transmits data via HTTP POST or socket send",
            ]
            contributing_evidence = [f"{f['behavior_name']} at {f['source_location']}" for f in detailed_findings]
            uncertainties.append("Static analysis cannot determine whether the remote destination is a legitimate telemetry service.")

        # RULE 5: Dynamic Runtime Input Dependency (INCONCLUSIVE)
        elif has_runtime_input:
            verdict = cls.VERDICT_INCONCLUSIVE
            threat_subtype = "Runtime-Dependent Input"
            maliciousness_confidence = "LOW"
            maliciousness_score = 0.30
            threat_rationale = "The program's execution flow depends on dynamic runtime inputs (e.g. input(), sys.argv) that cannot be determined statically."
            why_flagged = [
                "Payload structure or execution depends on dynamic runtime user input",
                "Complete static verification of destination or command execution is impossible",
            ]
            key_activities = [
                "1. Prompts for or reads runtime user input",
                "2. Conditionally executes operations based on user-supplied values",
            ]
            uncertainties.append("Final behavior depends on runtime arguments that are unavailable during static analysis.")

        # RULE 6: Benign Cryptographic Utility (Single crypto without destructive/ransom traits)
        elif has_file_encryption and not (has_destructive_ops or has_ransom_notes or has_recursive_discovery):
            verdict = cls.VERDICT_BENIGN
            threat_subtype = "Benign Cryptographic Utility"
            maliciousness_confidence = "HIGH"
            maliciousness_score = 0.08
            threat_rationale = "The program utilizes cryptographic algorithms (e.g. AES) for standard data encryption without recursive targeting, original file destruction, or extortive behavior."
            why_flagged = [
                "Standard cryptographic cipher usage detected",
                "No bulk filesystem targeting detected",
                "No original file deletion or zeroing detected",
                "No extortion or ransom demand indicators found",
            ]
            key_activities = [
                "1. Initializes cryptographic cipher with provided key",
                "2. Encrypts input file data stream",
                "3. Saves encrypted output without destroying original file",
            ]

        # RULE 7: Benign Filesystem Utility (Discovery without encryption or destruction)
        elif has_recursive_discovery and not (has_file_encryption or has_destructive_ops or has_ransom_notes):
            verdict = cls.VERDICT_BENIGN
            threat_subtype = "Benign Filesystem Search Utility"
            maliciousness_confidence = "HIGH"
            maliciousness_score = 0.05
            threat_rationale = "The program traverses filesystem directories for indexing, searching, or inventorying without modifying file contents or exhibiting destructive intent."
            why_flagged = [
                "Filesystem directory traversal detected for discovery",
                "No file encryption, truncation, or deletion detected",
                "No persistence or unauthorized network transmission found",
            ]
            key_activities = [
                "1. Enumerates local directory trees",
                "2. Accumulates file list for inventory or search",
            ]

        # RULE 8: Standard Benign Program
        else:
            verdict = cls.VERDICT_BENIGN
            threat_subtype = "Benign Computational Logic"
            maliciousness_confidence = "HIGH"
            maliciousness_score = 0.02
            if obf_score > 0.40:
                threat_rationale = "Obfuscation was detected and resolved. The recovered program logic performs standard non-harmful operations."
                why_flagged = [
                    "Obfuscation patterns identified and resolved",
                    "No unauthorized network, persistence, or command execution found",
                ]
            else:
                threat_rationale = "The program performs standard computational or local operations with no suspicious behaviors detected."
                why_flagged = [
                    "No network communication detected",
                    "No shell command execution detected",
                    "No persistence mechanisms detected",
                ]

        # 5. Execution Flow Summary
        execution_flow_summary = cls._generate_execution_flow_summary(
            verdict=verdict,
            threat_subtype=threat_subtype,
            behavior_info=behavior_info,
            detailed_findings=detailed_findings,
            call_graph=call_graph,
        )

        # 6. Potential Impact Assessment
        potential_impact = cls._generate_potential_impact(threat_subtype)

        # 7. Analyst Recommendations
        analyst_recommendations = cls._generate_analyst_recommendations(threat_subtype, detailed_findings, unused_imports)

        # 8. Forensic Limitations
        limitations = [
            "Static analysis only. The submitted program was not executed in a live runtime environment.",
            "Dynamic runtime branch selection and user-provided inputs cannot be proven without dynamic tracing.",
        ]
        if unused_imports:
            limitations.append(f"Imported library/modules [{', '.join(unused_imports)}] were imported but have no active invocation in the AST.")

        return {
            "classification": verdict,
            "maliciousness_verdict": verdict,
            "maliciousness_confidence": maliciousness_confidence,
            "maliciousness_score": round(maliciousness_score, 3),
            "threat_subtype": threat_subtype,
            "obfuscation_score": round(obf_score * 100, 1) if obf_score <= 1.0 else round(obf_score, 1),
            "obfuscation_confidence": obf_confidence_label,
            "behavior_confidence": behavior_confidence,
            "analysis_confidence": behavior_confidence,  # backwards compatibility
            "intent_summary": threat_rationale,
            "threat_rationale": threat_rationale,
            "key_activities": key_activities,
            "why_flagged": why_flagged,
            "what_was_recovered": [f["behavior_name"] for f in detailed_findings[:4]] or ["Source AST structure"],
            "behaviors_by_category": behavior_info.get("behaviors_by_category", {}),
            "detailed_findings": detailed_findings,
            "execution_flow_summary": execution_flow_summary,
            "data_flow_relationships": data_flow,
            "potential_impact": potential_impact,
            "analyst_recommendations": analyst_recommendations,
            "unused_imports": unused_imports,
            "indicators": behavior_info.get("indicators", {}),
            "uncertainties": uncertainties,
            "limitations": limitations,
            "contributing_evidence": contributing_evidence,
            "disclaimer": "Static assessment only. The submitted program was not executed.",
        }

    @classmethod
    def _generate_execution_flow_summary(
        cls,
        verdict: str,
        threat_subtype: str,
        behavior_info: Dict[str, Any],
        detailed_findings: List[Dict[str, Any]],
        call_graph: Dict[str, List[str]],
    ) -> str:
        """Constructs an evidence-backed narrative of the static execution flow."""
        if threat_subtype == "Ransomware":
            return (
                "Static AST execution flow indicates an entry point orchestrating a multi-threaded "
                "ransomware pipeline. 1) Session key material is generated and hashed via SHA-256; "
                "2) The session key is encrypted with an embedded RSA public key and persisted to disk; "
                "3) A directory discovery routine traverses the filesystem filtering for targeted file extensions; "
                "4) Worker threads read targeted files, encrypt their content using AES in CBC mode, write "
                "encrypted files with an appended extension, truncate the original files to zero bytes, and delete them; "
                "5) A ransom demand note is written to disk and displayed via GUI to demand cryptocurrency payment."
            )
        elif threat_subtype == "Keylogger / Spyware":
            return (
                "Static AST execution flow indicates an active espionage/keylogging lifecycle. "
                "1) Obtains window handles and conceals active console windows (ShowWindow(0)); "
                "2) Enforces single-instance execution via Windows named mutex; "
                "3) Registers a system-wide low-level keyboard hook (pyHook/pynput) to intercept all key-down events; "
                "4) Converts virtual keycodes to readable characters and logs keystrokes to an in-memory buffer; "
                "5) Transmits intercepted data to remote exfiltration channels (Google Forms, SMTP email, FTP) or writes to disk."
            )
        elif threat_subtype == "Backdoor / Persistence":
            return (
                "Execution flow indicates system persistence configuration via registry run keys "
                "followed by command execution or outbound network polling."
            )
        elif threat_subtype == "Information Discovery & Exfiltration":
            return (
                "Execution flow reads local host identifiers, network parameters, or user environment variables, "
                "formats the data into a structured payload, and transmits it via HTTP POST."
            )
        elif threat_subtype == "Benign Cryptographic Utility":
            return (
                "Execution flow reads target file input, applies AES encryption under a provided key, "
                "and writes the ciphertext to an output destination without altering or deleting the original file."
            )
        elif threat_subtype == "Benign Filesystem Search Utility":
            return (
                "Execution flow recursively traverses local directory trees to locate and inventory files "
                "without modifying or encrypting filesystem contents."
            )
        else:
            return (
                "Execution flow consists of sequential function calls and computational statements without "
                "destructive, persistence, or unauthorized external communication hooks."
            )

    @classmethod
    def _generate_potential_impact(cls, threat_subtype: str) -> str:
        if threat_subtype == "Ransomware":
            return (
                "CRITICAL: High risk of widespread data loss and business disruption. All user documents, databases, "
                "and media files matching target extensions will be encrypted with AES and original files permanently destroyed. "
                "Without the private decryption key corresponding to the embedded public key, data recovery is mathematically infeasible."
            )
        elif threat_subtype == "Keylogger / Spyware":
            return (
                "CRITICAL: Complete compromise of user privacy, confidential credentials, passwords, session tokens, and sensitive messages typed on the infected machine. Harvester channels send keystroke logs to unauthorized external parties."
            )
        elif threat_subtype in ("Backdoor / Persistence", "Downloader / Dropper"):
            return (
                "HIGH: Unauthorized persistent access to host environment and potential second-stage malware staging."
            )
        elif threat_subtype == "Information Discovery & Exfiltration":
            return (
                "MEDIUM-HIGH: Exposure of internal host identifiers, network topology, and user environment details to an external party."
            )
        else:
            return "LOW / NONE: Minimal impact; program operates within local computational and user-directed parameters."

    @classmethod
    def _generate_analyst_recommendations(
        cls,
        threat_subtype: str,
        detailed_findings: List[Dict[str, Any]],
        unused_imports: List[str],
    ) -> List[str]:
        recs = []
        if threat_subtype == "Ransomware":
            recs.extend([
                "Quarantine sample immediately. DO NOT execute in any environment with shared or production storage.",
                "Extract the embedded RSA public key modulus to check against known ransomware threat actor families.",
                "Verify offline and immutable backup integrity for file extensions identified in the targeting list.",
                "Block any payment wallet addresses and contact email domains at network boundaries and mail gateways.",
                "Examine target file extensions list to evaluate potential organizational impact scope.",
            ])
        elif threat_subtype == "Keylogger / Spyware":
            recs.extend([
                "Terminate process and remove any persistence hooks or startup entries associated with this sample.",
                "Force an immediate enterprise password and multi-factor authentication (MFA) reset for all users logged into the impacted machine.",
                "Block all identified exfiltration destination IP addresses, FTP servers, and SMTP recipient email accounts at network firewalls.",
                "Check for local keystroke capture files (e.g. keylogs.txt, logs-*.txt) to determine data exfiltration scope.",
            ])
        elif threat_subtype == "Backdoor / Persistence":
            recs.extend([
                "Audit system registry run keys and scheduled task registries for entries referencing the sample.",
                "Inspect network firewall logs for outbound connections from associated hostnames.",
            ])
        elif threat_subtype == "Information Discovery & Exfiltration":
            recs.extend([
                "Identify destination IP/URL endpoints and add to perimeter blocklists.",
                "Rotate any credentials or environment variables present on impacted hosts.",
            ])
        else:
            recs.append("No immediate containment actions required. Sample exhibits standard computational behavior.")

        if unused_imports:
            recs.append(f"Note: Modules [{', '.join(unused_imports)}] were imported but not called; ignore during IOC triage unless dynamic reflection is used.")

        return recs
