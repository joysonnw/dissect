"""
Prompt and structural representation builder for Transformer-based code reconstruction.
Formats raw code and structural metadata (AST summaries, CFG metrics, obfuscation tags)
into conditioned inputs for seq2seq code models.
"""

from typing import Dict, Any, Optional


class PromptBuilder:
    """Constructs conditioning prompts for the AI deobfuscation model."""

    @staticmethod
    def build_seq2seq_prompt(obfuscated_code: str) -> str:
        """Standard sequence-to-sequence input baseline (Transformer-only)."""
        return f"<deobfuscate>\n{obfuscated_code.strip()}\n<clean>"

    @staticmethod
    def build_structure_aware_prompt(
        obfuscated_code: str,
        ast_summary: Optional[Dict[str, Any]] = None,
        cfg_summary: Optional[Dict[str, Any]] = None,
        obfuscation_patterns: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Structure-aware input representation incorporating AST, CFG, and pattern tags.
        This provides the structural priors central to the DISSECT research hypothesis.
        """
        structural_tokens = []

        if obfuscation_patterns:
            patterns = [p["pattern"] for p in obfuscation_patterns.get("detailed_findings", [])]
            if patterns:
                structural_tokens.append(f"PATTERNS: {', '.join(patterns[:4])}")

        if ast_summary and ast_summary.get("success"):
            struct_counts = ast_summary.get("structural_counts", {})
            funcs = struct_counts.get("functions", 0)
            classes = struct_counts.get("classes", 0)
            loops = struct_counts.get("loops", 0)
            conds = struct_counts.get("conditionals", 0)
            structural_tokens.append(f"AST: funcs={funcs} classes={classes} loops={loops} conds={conds}")

        if cfg_summary and cfg_summary.get("success"):
            metrics = cfg_summary.get("metrics", {})
            nodes = metrics.get("node_count", 0)
            edges = metrics.get("edge_count", 0)
            density = metrics.get("graph_density", 0.0)
            structural_tokens.append(f"CFG: nodes={nodes} edges={edges} density={density}")

        header = " | ".join(structural_tokens)
        if header:
            prompt = f"<meta> {header} </meta>\n<deobfuscate>\n{obfuscated_code.strip()}\n<clean>"
        else:
            prompt = f"<deobfuscate>\n{obfuscated_code.strip()}\n<clean>"

        return prompt
