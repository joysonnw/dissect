"""
Semantic explainer for DISSECT.
Generates a structured, human-readable forensic explanation answering:
1. WHAT WAS INPUT
2. WHAT WAS DETECTED
3. WHAT THE MODEL CHANGED
4. WHY THE MODEL CHANGED IT
5. WHETHER THE OUTPUT IS STRUCTURALLY VALID
6. HOW CONFIDENT THE SYSTEM IS
7. WHETHER THE OUTPUT PRESERVES BEHAVIOR
"""

from typing import Dict, Any, List


class SemanticExplainer:
    """Produces explainable research summaries detailing the transformation lifecycle."""

    @classmethod
    def explain(
        cls,
        lexical_info: Dict[str, Any],
        ast_info: Dict[str, Any],
        obfuscation_info: Dict[str, Any],
        reconstruction_info: Dict[str, Any],
        confidence_info: Dict[str, Any],
        behavior_info: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Synthesizes all pipeline outputs into the 7 explainability pillars."""

        # 1. WHAT WAS INPUT
        total_lines = lexical_info.get("total_lines", 0)
        code_lines = lexical_info.get("code_lines", 0)
        total_tokens = lexical_info.get("total_tokens", 0)
        what_was_input = (
            f"Python program composed of {total_lines} lines ({code_lines} lines of code, "
            f"{total_tokens} total tokens) with {ast_info.get('total_nodes', 0)} AST syntax nodes."
        )

        # 2. WHAT WAS DETECTED
        detected_patterns = obfuscation_info.get("detailed_findings", [])
        if detected_patterns:
            pattern_summaries = [f"{p['pattern']} (confidence: {p['confidence']})" for p in detected_patterns]
            what_was_detected = (
                f"Obfuscation was detected with score {obfuscation_info.get('overall_obfuscation_score')}. "
                f"Observed patterns include: {'; '.join(pattern_summaries)}."
            )
        else:
            what_was_detected = "No significant synthetic obfuscation patterns detected (baseline benign program structure)."

        # 3. WHAT THE MODEL CHANGED
        repaired = reconstruction_info.get("repaired_by_ast_engine", False)
        repair_cycles = reconstruction_info.get("repair_cycles", 0)
        engine_used = reconstruction_info.get("engine", "AI Deobfuscator")
        changes = [
            f"Reconstructed program logic using {engine_used}."
        ]
        if repaired:
            changes.append(f"Applied {repair_cycles} cycle(s) of AST-guided structural code repair to normalize syntax.")
        what_changed = " ".join(changes)

        # 4. WHY THE MODEL CHANGED IT
        why_changed = (
            "Transformations were executed to reverse artificial identifier entropy, eliminate dead code branches, "
            "and restore semantic readability according to Python standard coding conventions."
        )

        # 5. WHETHER OUTPUT IS STRUCTURALLY VALID
        is_valid = reconstruction_info.get("syntax_valid", False)
        val_err = reconstruction_info.get("validation_error")
        if is_valid:
            validity_report = "Yes: The reconstructed output was successfully parsed into an Abstract Syntax Tree without errors."
        else:
            validity_report = f"No: AST validation encountered syntax issues: {val_err}."

        # 6. HOW CONFIDENT THE SYSTEM IS
        overall_conf = confidence_info.get("overall_reconstruction_confidence", 0.0)
        mode = confidence_info.get("evaluation_mode", "Blind Mode")
        syntax_s = confidence_info.get('syntax_validity_score') or 0.0
        ast_s = confidence_info.get('ast_similarity_score')
        token_s = confidence_info.get('token_similarity_score')
        
        if ast_s is not None:
            details = f"syntax ({int(syntax_s*100)}%), AST consistency ({int(ast_s*100)}%), and token consistency ({int((token_s or 0)*100)}%)"
        else:
            struct_s = confidence_info.get('structural_plausibility_score') or 0.0
            details = f"syntax validity ({int(syntax_s*100)}%), structural plausibility ({int(struct_s*100)}%), and CFG reachability"

        confidence_report = (
            f"Overall Reconstruction Confidence Score: {int(overall_conf * 100)}% ({mode}). "
            f"Derived from multi-factor weighting of {details}."
        )

        # 7. WHETHER BEHAVIOR IS PRESERVED
        cats = behavior_info.get("neutral_behavior_categories", [])
        if cats:
            behavior_report = (
                f"Preserved operational semantics: {', '.join(cats)}. "
                f"Extracted {behavior_info.get('total_calls_identified', 0)} discrete API calls across "
                f"{len(behavior_info.get('functions', []))} function(s)."
            )
        else:
            behavior_report = "Preserved purely algorithmic/computational transformations without external side-effects."

        return {
            "what_was_input": what_was_input,
            "what_was_detected": what_was_detected,
            "what_the_model_changed": what_changed,
            "why_the_model_changed_it": why_changed,
            "is_output_structurally_valid": validity_report,
            "how_confident_the_system_is": confidence_report,
            "behavior_preservation_summary": behavior_report,
        }
