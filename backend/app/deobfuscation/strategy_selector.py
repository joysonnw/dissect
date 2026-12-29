"""
Dynamic Deobfuscation Strategy Selector for DISSECT.
Evaluates detected obfuscation techniques, syntax structure, and program complexity
to dynamically select an optimal recovery strategy (Deterministic, Neural, or Hybrid).
"""

from typing import Dict, Any, List


class DeobfuscationStrategySelector:
    """Selects targeted deobfuscation passes based on concrete detected obfuscation techniques."""

    @classmethod
    def select_strategy(
        cls,
        obfuscation_info: Dict[str, Any],
        parsed_program: Dict[str, Any],
        ast_info: Dict[str, Any],
        neural_model_available: bool = False,
    ) -> Dict[str, Any]:
        """
        Dynamically analyzes obfuscation evidence and returns the chosen strategy and passes.
        """
        is_obfuscated = obfuscation_info.get("is_obfuscated", False)
        pattern_scores = obfuscation_info.get("pattern_scores", {})
        overall_score = obfuscation_info.get("overall_obfuscation_score", 0.0)

        # If no obfuscation is detected, skip deobfuscation
        if not is_obfuscated and overall_score < 0.20:
            return {
                "primary_strategy": "NO_OBFUSCATION",
                "strategy_label": "Direct Analysis (No Obfuscation Detected)",
                "active_passes": [],
                "rationale": "Source code contains no significant obfuscation patterns. Original structure is analyzed directly.",
                "requires_neural": False,
                "skip_deobfuscation": True,
            }

        active_passes: List[str] = []
        pass_descriptions: List[str] = []

        # 1. String & Constant Decoding
        if pattern_scores.get("string_encoding", 0.0) > 0.3 or any(s.get("is_hex_candidate") or s.get("is_base64_candidate") for s in parsed_program.get("strings", [])):
            active_passes.append("CONSTANT_DECODING")
            pass_descriptions.append("Safe static evaluation of Base64, hex, and byte array constants")

        # 2. Expression Simplification & Lambda Unwrapping
        if pattern_scores.get("literal_transformation", 0.0) > 0.3 or pattern_scores.get("lambda_nesting", 0.0) > 0.3 or "^" in str(parsed_program.get("literals", [])):
            active_passes.append("EXPRESSION_SIMPLIFICATION")
            pass_descriptions.append("Fixed-point arithmetic reduction, bitwise XOR folding, and lambda unwrapping")

        # 3. Dynamic Execution Unwrapping & State Machine Normalization
        if pattern_scores.get("dynamic_evaluation", 0.0) > 0.4 or pattern_scores.get("control_flow_flattening", 0.0) > 0.4 or parsed_program.get("dynamic_execution"):
            active_passes.append("DYNAMIC_UNWRAPPING")
            pass_descriptions.append("Removal of exec/eval harnesses, secondary AST inlining, and state dispatch flattening")

        # 4. Dead Code & Opaque Predicate Pruning
        if pattern_scores.get("dead_code_insertion", 0.0) > 0.3:
            active_passes.append("OPAQUE_PREDICATE_PRUNING")
            pass_descriptions.append("Pruning statically unreachable branches (e.g. if False) and inert loops")

        # 5. Identifier Normalization
        if pattern_scores.get("identifier_mangling", 0.0) > 0.3 or parsed_program.get("lexical_metrics", {}).get("mangled_ratio", 0.0) > 0.25:
            active_passes.append("IDENTIFIER_NORMALIZATION")
            pass_descriptions.append("Scope-aware renaming of mangled hex identifiers to clean semantic variable names")

        # Determine strategy classification
        requires_neural = False
        if len(active_passes) >= 3 or overall_score > 0.75 or pattern_scores.get("pyarmor_signature", 0.0) > 0.7:
            primary_strategy = "HYBRID"
            strategy_label = "Multi-Tier Hybrid Deobfuscation"
            requires_neural = neural_model_available
        elif len(active_passes) == 1 and active_passes[0] == "CONSTANT_DECODING":
            primary_strategy = "CONSTANT_DECODING"
            strategy_label = "Targeted Constant Decoding"
        elif len(active_passes) == 1 and active_passes[0] == "IDENTIFIER_NORMALIZATION":
            primary_strategy = "AST_RECOVERY"
            strategy_label = "AST Identifier Recovery"
        elif active_passes:
            primary_strategy = "DETERMINISTIC_PASSES"
            strategy_label = "Multi-Pass Static Deobfuscation"
        else:
            primary_strategy = "AST_RECOVERY"
            strategy_label = "Syntactic AST Recovery"
            active_passes.append("AST_NORMALIZATION")

        rationale = f"Selected {strategy_label} based on {len(active_passes)} detected transformation patterns: {', '.join(active_passes)}."

        return {
            "primary_strategy": primary_strategy,
            "strategy_label": strategy_label,
            "active_passes": active_passes,
            "pass_descriptions": pass_descriptions,
            "rationale": rationale,
            "requires_neural": requires_neural,
            "skip_deobfuscation": False,
        }
