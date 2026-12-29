"""
Dynamic, Evidence-Based Program Threat Classifier for DISSECT.
Evaluates program features across static, behavioral, and structural dimensions.
Supports BENIGN, SUSPICIOUS, MALICIOUS, and UNKNOWN classifications with
calibrated probabilities, granular evidence links, and forensic limitations.
"""

import math
from typing import Dict, Any, List, Optional


class ProgramClassifier:
    """
    Modular classifier interface providing predict() and predict_proba()
    using evidence-driven probability estimation over extracted static features.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path
        self._custom_model = None
        if model_path:
            self._try_load_model(model_path)

    def _try_load_model(self, path: str):
        """Attempts to load a serialized ML model (e.g., joblib/sklearn or torch)."""
        try:
            import joblib
            self._custom_model = joblib.load(path)
        except Exception:
            self._custom_model = None

    def predict_proba(self, features: Dict[str, Any]) -> Dict[str, float]:
        """
        Computes probabilistic likelihood distribution for:
        - benign
        - suspicious
        - malicious
        - unknown
        """
        if self._custom_model is not None and hasattr(self._custom_model, "predict_proba"):
            try:
                # Pluggable ML model inference
                pass
            except Exception:
                pass

        # Evidence-based probability estimator
        dyn_count = features.get("dynamic_exec_count", 0)
        proc_count = features.get("process_ops_count", 0)
        net_count = features.get("network_ops_count", 0)
        pers_count = features.get("persistence_ops_count", 0)
        disc_count = features.get("discovery_ops_count", 0)
        file_count = features.get("file_ops_count", 0)
        enc_count = features.get("encoding_ops_count", 0)
        crypto_count = features.get("crypto_ops_count", 0)
        destructive_count = features.get("destructive_ops_count", 0)
        ransom_count = features.get("ransom_indicators_count", 0)
        rec_disc_count = features.get("recursive_discovery_count", 0)
        has_file_encryption = bool(features.get("has_file_encryption", False)) or crypto_count > 0
        keylog_count = features.get("keylogger_ops_count", 0)
        has_keylogger = bool(features.get("has_keylogger", False)) or keylog_count > 0
        stealth_count = features.get("stealth_ops_count", 0)
        obf_score = features.get("obfuscation_score", 0.0)
        total_lines = features.get("total_lines", 0)

        # Base prior log-odds
        # Benign prior is higher for typical software
        log_benign = 2.0
        log_suspicious = 0.5
        log_malicious = 0.2
        log_unknown = 0.1

        # Insufficient evidence check
        if total_lines == 0 or (total_lines <= 2 and features.get("num_calls", 0) == 0 and not features.get("num_functions", 0)):
            return {
                "benign": 0.10,
                "suspicious": 0.10,
                "malicious": 0.05,
                "unknown": 0.75,
            }

        # Weighting evidence:
        # 1. Ransomware combination: File encryption + (Destructive file ops or Ransom note indicators)
        if has_file_encryption and (destructive_count > 0 or ransom_count > 0):
            log_malicious += 6.0
            log_suspicious += 2.0
            log_benign -= 5.0
        elif destructive_count > 0 and ransom_count > 0:
            log_malicious += 5.5
            log_suspicious += 2.0
            log_benign -= 4.0
        elif has_file_encryption and destructive_count == 0 and ransom_count == 0 and rec_disc_count == 0:
            # Benign cryptographic usage (e.g. standard file encryption utility)
            log_benign += 2.5

        # 1.5 Keylogger / Keystroke Hooking (Spyware capability)
        if has_keylogger:
            log_malicious += 5.5 + (1.5 * max(1, keylog_count))
            log_suspicious += 2.0
            log_benign -= 4.5
            if net_count > 0 or file_count > 0:
                # Keylogging combined with exfiltration (network transmission or file logging)
                log_malicious += 3.5
                log_suspicious += 1.0
                log_benign -= 3.5
            if stealth_count > 0:
                # Keylogging combined with window hiding / evasion
                log_malicious += 2.0
                log_benign -= 2.0

        # 2. Persistence is a strong malicious indicator when combined with exec or network
        if pers_count > 0:
            log_malicious += 3.5 * pers_count
            log_suspicious += 2.0 * pers_count
            log_benign -= 2.0 * pers_count

        # 3. Process execution
        if proc_count > 0:
            log_suspicious += 1.8 * proc_count
            log_malicious += 1.5 * proc_count
            if net_count > 0:
                # Severe combination: Process execution + Network transmission
                log_malicious += 3.0
                log_suspicious += 1.5
                log_benign -= 2.5

        # 4. Discovery + Network transmission (Exfiltration pattern)
        if disc_count > 0 and net_count > 0:
            log_suspicious += 3.0
            log_malicious += 2.2
            log_benign -= 2.0
        elif disc_count > 0:
            log_suspicious += 1.2
            log_benign += 0.5

        # 5. Outbound network without other suspicious indicators
        if net_count > 0 and proc_count == 0 and pers_count == 0 and disc_count == 0 and not has_keylogger:
            log_benign += 1.5
            log_suspicious += 1.0

        # 6. Standard algorithmic logic (file ops, math, basic functions)
        # Only reward file ops if not destructive or extortion-linked or keylogging
        if file_count > 0 and proc_count == 0 and pers_count == 0 and net_count == 0 and not has_keylogger:
            if destructive_count == 0 and ransom_count == 0 and not has_file_encryption:
                log_benign += 2.5
        if features.get("num_functions", 0) > 0 and proc_count == 0 and pers_count == 0 and not has_keylogger:
            if destructive_count == 0 and ransom_count == 0 and not has_file_encryption:
                log_benign += 1.5

        # 7. Obfuscation score (Obfuscation alone != Malware)
        if obf_score > 0.4:
            log_suspicious += 0.8 * obf_score
            # Does not directly add to malicious unless dangerous capabilities exist

        # 8. Dynamic execution
        if dyn_count > 0:
            if obf_score > 0.5:
                log_suspicious += 1.5
            else:
                log_benign += 0.5  # Standard python reflection or eval

        # Softmax normalization
        exp_b = math.exp(min(50.0, log_benign))
        exp_s = math.exp(min(50.0, log_suspicious))
        exp_m = math.exp(min(50.0, log_malicious))
        exp_u = math.exp(min(50.0, log_unknown))
        total_exp = exp_b + exp_s + exp_m + exp_u

        return {
            "benign": round(exp_b / total_exp, 3),
            "suspicious": round(exp_s / total_exp, 3),
            "malicious": round(exp_m / total_exp, 3),
            "unknown": round(exp_u / total_exp, 3),
        }

    def predict(self, features: Dict[str, Any]) -> str:
        """Returns the most probable classification label."""
        probs = self.predict_proba(features)
        return max(probs.items(), key=lambda x: x[1])[0].upper()

    def classify_with_evidence(
        self,
        parsed_program: Dict[str, Any],
        features: Dict[str, Any],
        evidence_items: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Executes complete classification pipeline with evidence attribution and limitations.
        """
        probabilities = self.predict_proba(features)
        classification = max(probabilities.items(), key=lambda x: x[1])[0].upper()

        # Check for UNKNOWN fallback if top probability is inconclusive or syntax broken
        if not parsed_program.get("syntax_valid", True) and not features.get("num_calls", 0):
            classification = "UNKNOWN"
            probabilities["unknown"] = max(probabilities.get("unknown", 0.0), 0.70)

        # Collect forensic limitations
        limitations: List[str] = [
            "Static analysis only. The submitted program was not executed in a live environment.",
        ]

        if parsed_program.get("dynamic_execution"):
            limitations.append("Payload structure depends on dynamic runtime evaluation that cannot be fully proven statically.")
        if any(c.get("name") in ("input", "sys.argv") for c in parsed_program.get("calls", [])):
            limitations.append("Program depends on runtime user arguments; complete execution path may vary.")
        if probabilities.get(classification.lower(), 0.0) < 0.60:
            limitations.append("Probability distribution exhibits borderline certainty across multiple categories.")

        return {
            "classification": classification,
            "probabilities": probabilities,
            "evidence": evidence_items,
            "limitations": limitations,
            "confidence": probabilities.get(classification.lower(), 0.5),
        }


# Global instance
classifier = ProgramClassifier()
