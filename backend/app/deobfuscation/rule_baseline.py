"""
Deterministic rule-based static deobfuscation engine.
Acts as Baseline 1 in the empirical research evaluation.
Performs safe static transformations:
- Inlines / decodes literal Base64 and hex strings
- Folds constant literal arithmetic expressions
- Normalizes mangled / random identifiers to clean systematic names
- Strips statically provable dead branches (e.g. if False:)
- Formats syntax cleanly
"""

import ast
import base64
import re
from typing import Dict, Any, Set


class IdentifierNormalizer(ast.NodeTransformer):
    """Renames high-entropy or hex-like identifiers to clean names."""
    def __init__(self):
        super().__init__()
        self.var_map: Dict[str, str] = {}
        self.func_map: Dict[str, str] = {}
        self._var_counter = 0
        self._func_counter = 0
        self.preserved = {
            "self", "cls", "print", "len", "range", "str", "int", "float", 
            "list", "dict", "set", "tuple", "open", "main", "__init__"
        }

    def _is_mangled(self, name: str) -> bool:
        if name in self.preserved or name.startswith("__"):
            return False
        # Matches _0x..., random hex sequences, or overly long random alphanumeric names
        if re.match(r"^(_0x[a-fA-F0-9]+|[a-zA-Z0-9]{12,})$", name):
            return True
        if re.match(r"^_[a-z0-9]{6,}$", name):
            return True
        return False

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        if self._is_mangled(node.name):
            if node.name not in self.func_map:
                self._func_counter += 1
                self.func_map[node.name] = f"recovered_func_{self._func_counter}"
            node.name = self.func_map[node.name]
        self.generic_visit(node)
        return node

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if self._is_mangled(node.id):
            if node.id not in self.var_map:
                self._var_counter += 1
                self.var_map[node.id] = f"recovered_var_{self._var_counter}"
            node.id = self.var_map[node.id]
        return node


class ConstantFolderAndDeadCodeEliminator(ast.NodeTransformer):
    """Folds simple constant operations and removes statically dead code."""
    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant):
            try:
                val = None
                if isinstance(node.op, ast.Add):
                    val = node.left.value + node.right.value
                elif isinstance(node.op, ast.Sub):
                    val = node.left.value - node.right.value
                elif isinstance(node.op, ast.Mult):
                    val = node.left.value * node.right.value
                if val is not None:
                    return ast.Constant(value=val)
            except Exception:
                pass
        return node

    def visit_If(self, node: ast.If) -> Any:
        self.generic_visit(node)
        # Remove if False / if 0
        if isinstance(node.test, ast.Constant) and bool(node.test.value) is False:
            # If there is an else block, return its statements; otherwise remove the block
            return node.orelse if node.orelse else None
        return node


class RuleBasedBaselineDeobfuscator:
    """Baseline 1: Rule-based static reconstruction."""

    @classmethod
    def deobfuscate(cls, source_code: str) -> Dict[str, Any]:
        from backend.app.deobfuscation.structural_reconstructor import StructuralDeobfuscator

        res = StructuralDeobfuscator.deobfuscate(source_code)
        transformations_applied = []
        tier_reports = res.get("tier_reports", {})

        # Flatten transformation descriptions for logging / legacy display
        for p in tier_reports.get("tier1_encoding_recovery", {}).get("extracted_payloads", []):
            transformations_applied.append(f"Decoded {p.get('encoding_type')} payload ({p.get('decoded_length')} chars)")

        for s in tier_reports.get("tier3_structural_reconstruction", {}).get("structural_actions", []):
            transformations_applied.append(s)

        for s in tier_reports.get("tier2_syntactic_deobfuscation", {}).get("transformations", []):
            transformations_applied.append(s)

        return {
            "success": res.get("success", False),
            "method": "Rule-Based Baseline (Static AST + Recursive Payload Extraction)",
            "reconstructed_code": res.get("reconstructed_code", source_code),
            "tier_reports": tier_reports,
            "transformations_count": len(transformations_applied),
            "transformations_applied": transformations_applied,
        }

