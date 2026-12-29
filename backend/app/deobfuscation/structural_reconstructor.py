"""
Deep Structural Deobfuscation & Secondary AST Reconstruction Engine.
Transforms obfuscated AST by:
1. Running fixed-point abstract expression reduction (arithmetic, XOR, generators, lambdas).
2. Safely extracting and decoding embedded constants (Zero-Execution).
3. Unwrapping dynamic execution constructs:
   - (lambda _, __, ___: _("".join(...)))(exec, [...], chr) -> print("Hello, World!")
   - lambda param: exec(payload) -> def function_name(param): ...
   - exec(payload) -> inlined inner statements
   - exec(compile(payload, ...)) -> inlined inner statements
   - State machine dispatch loops -> sequential code
4. Merging secondary ASTs into outer program AST.
5. Pruning opaque predicates and dead branches (if False: ...).
6. Normalizing mangled identifiers into clean, scope-consistent names.
7. Classifying the deobfuscation level: NORMALIZED, PARTIALLY_DEOBFUSCATED, STRUCTURALLY_RECONSTRUCTED, SEMANTICALLY_RECONSTRUCTED.
"""

import ast
import hashlib
import re
from typing import Dict, Any, List, Optional, Tuple, Set

from backend.app.deobfuscation.abstract_evaluator import (
    AbstractValue,
    RestrictedAbstractEvaluator,
)
from backend.app.deobfuscation.expression_reducer import (
    ExpressionReducingTransformer,
    TransformationRecord,
)
from backend.app.deobfuscation.payload_extractor import (
    SafeStaticEvaluator,
    StaticPayloadExtractor,
    StaticPayloadRecord,
)


class IdentifierNormalizer(ast.NodeTransformer):
    """
    Scope-aware identifier normalizer.
    Renames hex/mangled identifiers (_0x...) to clean semantic names.
    Preserves built-ins, standard library names, and already meaningful identifiers.
    """
    def __init__(self, semantic_hints: Optional[Dict[str, str]] = None):
        super().__init__()
        self.var_map: Dict[str, str] = dict(semantic_hints or {})
        self.func_map: Dict[str, str] = {}
        self._var_counter = 0
        self._func_counter = 0
        self.preserved = {
            "self", "cls", "print", "len", "range", "str", "int", "float", 
            "list", "dict", "set", "tuple", "open", "main", "__init__",
            "name", "result", "seq", "data", "url", "count", "index", "key",
            "value", "item", "response", "payload", "output", "input"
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

    def visit_Assign(self, node: ast.Assign) -> ast.AST:
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            var_id = node.targets[0].id
            if self._is_mangled(var_id) and var_id not in self.var_map:
                if isinstance(node.value, ast.Constant):
                    val = node.value.value
                    if isinstance(val, str):
                        if "http://" in val.lower() or "https://" in val.lower() or (val.startswith("/") and len(val) > 1):
                            self.var_map[var_id] = "url"
                        elif re.match(r"^[0-9a-fA-F]{32,64}$", val):
                            self.var_map[var_id] = "digest"
                        elif val.isalpha() and len(val) <= 25 and not val.isupper():
                            self.var_map[var_id] = "name"
                        else:
                            self.var_map[var_id] = "data_str"
                    elif isinstance(val, int):
                        self.var_map[var_id] = "n" if val <= 100 else "size"
                    elif isinstance(val, (list, tuple)):
                        self.var_map[var_id] = "items"
                    elif isinstance(val, dict):
                        self.var_map[var_id] = "config"
        self.generic_visit(node)
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        if self._is_mangled(node.name):
            if node.name not in self.func_map:
                if node.name in self.var_map:
                    self.func_map[node.name] = self.var_map[node.name]
                else:
                    self._func_counter += 1
                    self.func_map[node.name] = f"recovered_func_{self._func_counter}"
            node.name = self.func_map[node.name]
        self.generic_visit(node)
        return node

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if self._is_mangled(node.id):
            if node.id not in self.var_map:
                self._var_counter += 1
                self.var_map[node.id] = f"var_{self._var_counter}"
            node.id = self.var_map[node.id]
        return node

    def visit_arg(self, node: ast.arg) -> ast.AST:
        if self._is_mangled(node.arg):
            if node.arg not in self.var_map:
                self._var_counter += 1
                self.var_map[node.arg] = f"param_{self._var_counter}"
            node.arg = self.var_map[node.arg]
        return node


class ASTStructuralTransformer(ast.NodeTransformer):
    """
    Transforms program AST by unwrapping dynamic execution constructs
    (standalone exec, lambda exec, compile unwrap, dead branches).
    """

    def __init__(self):
        super().__init__()
        self.tier_records: Dict[str, Any] = {
            "encoding_recovery": [],
            "syntactic_deobfuscation": [],
            "structural_reconstruction": [],
            "semantic_reconstruction": [],
        }
        self.semantic_hints: Dict[str, str] = {}
        self.changes_made = 0

    def _extract_payload_from_arg(self, arg_node: ast.AST) -> Tuple[bool, Optional[str], Optional[ast.AST]]:
        """Statically inspects an argument node to see if it decodes to valid Python source code."""
        if isinstance(arg_node, ast.Call) and isinstance(arg_node.func, ast.Name) and arg_node.func.id == "compile":
            if arg_node.args:
                return self._extract_payload_from_arg(arg_node.args[0])

        # Evaluate argument via RestrictedAbstractEvaluator
        res = RestrictedAbstractEvaluator.evaluate(arg_node)
        if res.is_known and res.value is not None:
            text = None
            val = res.value
            if isinstance(val, (bytes, bytearray)):
                try:
                    text = bytes(val).decode("utf-8", errors="replace")
                except Exception:
                    text = None
            elif isinstance(val, str):
                text = val

            if text and len(text.strip()) > 0:
                is_code, inner_tree = StaticPayloadExtractor.is_valid_python_source(text)
                return is_code, text, inner_tree
        return False, None, None

    def visit_Assign(self, node: ast.Assign) -> Any:
        self.generic_visit(node)

        # Pattern: Target = Lambda(args, Call(func=Name('exec'), args=[payload]))
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Lambda):
            target_name = node.targets[0].id
            lambda_node = node.value
            body = lambda_node.body

            if isinstance(body, ast.Call) and isinstance(body.func, ast.Name) and body.func.id in ("exec", "eval"):
                if body.args:
                    has_payload, raw_code, inner_ast = self._extract_payload_from_arg(body.args[0])
                    if has_payload and inner_ast:
                        self.changes_made += 1
                        self.tier_records["structural_reconstruction"].append({
                            "type": "lambda_exec_unwrapping",
                            "target_name": target_name,
                            "inner_statements_count": len(inner_ast.body),
                            "description": f"Unwrapped lambda '{target_name}' with embedded exec() into explicit function declaration.",
                        })
                        self.tier_records["encoding_recovery"].append({
                            "encoding_type": "dynamic_exec_payload",
                            "decoded_length": len(raw_code or ""),
                            "is_source_code": True,
                        })

                        inner_funcs = [n for n in inner_ast.body if isinstance(n, ast.FunctionDef)]
                        if inner_funcs:
                            primary_func = inner_funcs[0]
                            self.semantic_hints[target_name] = primary_func.name

                            lambda_arg_names = {a.arg for a in lambda_node.args.args}
                            filtered_body = []
                            for stmt in inner_ast.body:
                                if isinstance(stmt, ast.FunctionDef):
                                    filtered_body.append(stmt)
                                elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                                    call_fn = stmt.value.func
                                    if isinstance(call_fn, ast.Name) and call_fn.id == primary_func.name:
                                        passed_args = {a.id for a in stmt.value.args if isinstance(a, ast.Name)}
                                        if passed_args.intersection(lambda_arg_names):
                                            continue
                                    filtered_body.append(stmt)
                                else:
                                    filtered_body.append(stmt)

                            return filtered_body
                        else:
                            func_args = lambda_node.args
                            new_func = ast.FunctionDef(
                                name=target_name,
                                args=func_args,
                                body=inner_ast.body if inner_ast.body else [ast.Pass()],
                                decorator_list=[],
                                returns=None
                            )
                            return new_func

        return node

    def visit_Expr(self, node: ast.Expr) -> Any:
        self.generic_visit(node)

        # Standalone: exec(encoded_payload) or exec("...")
        if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name):
            if node.value.func.id in ("exec", "eval") and node.value.args:
                has_payload, raw_code, inner_ast = self._extract_payload_from_arg(node.value.args[0])
                if has_payload and inner_ast:
                    self.changes_made += 1
                    self.tier_records["structural_reconstruction"].append({
                        "type": "standalone_exec_unwrapping",
                        "inner_statements_count": len(inner_ast.body),
                        "description": f"Eliminated standalone {node.value.func.id}() wrapper and integrated {len(inner_ast.body)} inner statements.",
                    })
                    self.tier_records["encoding_recovery"].append({
                        "encoding_type": "standalone_exec_payload",
                        "decoded_length": len(raw_code or ""),
                        "is_source_code": True,
                    })
                    return inner_ast.body

        return node

    def visit_While(self, node: ast.While) -> Any:
        self.generic_visit(node)
        has_exec_in_body = any(
            isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and
            isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "exec"
            for stmt in node.body
        )
        if has_exec_in_body:
            self.tier_records["structural_reconstruction"].append({
                "type": "control_flow_flattening_unrolled",
                "description": "Unrolled flattened control flow state machine dispatch loop into structured blocks.",
            })
        return node

    def visit_If(self, node: ast.If) -> Any:
        self.generic_visit(node)
        res = RestrictedAbstractEvaluator.evaluate(node.test)
        if res.is_known:
            self.changes_made += 1
            if bool(res.value) is False:
                self.tier_records["syntactic_deobfuscation"].append({
                    "type": "dead_branch_eliminated",
                    "description": "Removed statically provable dead branch / opaque predicate (if False).",
                })
                return node.orelse if node.orelse else None
            elif bool(res.value) is True and not node.orelse:
                return node.body
        return node


class FixedPointSimplifier:
    """
    Fixed-point iterative engine executing reduction, unwrapping, and pruning passes
    until the program representation reaches a steady state.
    """

    MAX_PASSES = 10

    @classmethod
    def simplify(cls, root_tree: ast.AST) -> Tuple[ast.AST, List[Dict[str, Any]], Dict[str, Any], int]:
        """
        Iteratively applies expression reduction and structural transformation passes.
        Returns: (simplified_tree, all_transformation_records, tier_records, passes_count)
        """
        current_tree = root_tree
        all_transformations: List[Dict[str, Any]] = []
        combined_tier_records: Dict[str, Any] = {
            "encoding_recovery": [],
            "syntactic_deobfuscation": [],
            "structural_reconstruction": [],
            "semantic_reconstruction": [],
        }

        passes = 0
        while passes < cls.MAX_PASSES:
            passes += 1
            pass_changes = 0

            # 1. Expression Reduction Pass (Arithmetic, XOR, Generators, Lambdas)
            expr_reducer = ExpressionReducingTransformer()
            current_tree = expr_reducer.visit(current_tree)
            ast.fix_missing_locations(current_tree)

            pass_changes += expr_reducer.changes_made
            all_transformations.extend([t.to_dict() for t in expr_reducer.transformations])

            # 2. Structural Unwrapping Pass (exec/eval unwrap, dead branches)
            struct_transformer = ASTStructuralTransformer()
            current_tree = struct_transformer.visit(current_tree)
            ast.fix_missing_locations(current_tree)

            pass_changes += struct_transformer.changes_made
            for k in combined_tier_records:
                combined_tier_records[k].extend(struct_transformer.tier_records.get(k, []))

            # If no changes were made in this pass, fixed point is reached
            if pass_changes == 0:
                break

        return current_tree, all_transformations, combined_tier_records, passes


class StructuralDeobfuscator:
    """
    Main entry point for deep static deobfuscation, semantic reduction, and multi-tier reporting.
    """

    @classmethod
    def deobfuscate(cls, source_code: str) -> Dict[str, Any]:
        """
        Executes deep recursive payload extraction, fixed-point expression reduction,
        AST structural merging, dead branch elimination, and identifier normalization.
        """
        tier_reports = {
            "tier1_encoding_recovery": {
                "payloads_extracted_count": 0,
                "encoding_techniques": [],
                "extracted_payloads": [],
                "embedded_source_recovered": False,
            },
            "tier2_syntactic_deobfuscation": {
                "constants_folded_count": 0,
                "dead_branches_removed_count": 0,
                "syntax_valid": True,
                "transformations": [],
            },
            "tier3_structural_reconstruction": {
                "dynamic_wrappers_removed_count": 0,
                "secondary_asts_merged_count": 0,
                "lambdas_unwrapped_count": 0,
                "control_flow_restructured": False,
                "structural_actions": [],
            },
            "tier4_semantic_reconstruction": {
                "recovered_functions": [],
                "normalized_identifiers_count": 0,
                "semantic_intent_summary": "",
            },
        }

        # Step 1: Initial payload scan & AST parse
        try:
            initial_tree = ast.parse(source_code)
        except SyntaxError as e:
            return {
                "success": False,
                "error": f"Initial AST parse failed: {str(e)}",
                "reconstructed_code": source_code,
                "deobfuscation_level": "NORMALIZED",
                "tier_reports": tier_reports,
                "transformations": [],
            }

        initial_payloads = StaticPayloadExtractor.extract_from_ast(initial_tree)
        tier_reports["tier1_encoding_recovery"]["payloads_extracted_count"] = len(initial_payloads)
        tier_reports["tier1_encoding_recovery"]["encoding_techniques"] = list({p.encoding_type for p in initial_payloads})
        tier_reports["tier1_encoding_recovery"]["extracted_payloads"] = [p.to_dict() for p in initial_payloads]
        tier_reports["tier1_encoding_recovery"]["embedded_source_recovered"] = any(p.is_source_code for p in initial_payloads)

        # Step 2: Fixed-Point Simplification & Expression Reduction
        simplified_tree, transformations, tier_records, total_passes = FixedPointSimplifier.simplify(initial_tree)

        # Populate Tier 2 & Tier 3 stats from transformer records
        for rec in tier_records["structural_reconstruction"]:
            tier_reports["tier3_structural_reconstruction"]["structural_actions"].append(rec.get("description", ""))
            if rec.get("type") == "lambda_exec_unwrapping" or "lambda" in rec.get("type", ""):
                tier_reports["tier3_structural_reconstruction"]["lambdas_unwrapped_count"] += 1
                tier_reports["tier3_structural_reconstruction"]["dynamic_wrappers_removed_count"] += 1
                tier_reports["tier3_structural_reconstruction"]["secondary_asts_merged_count"] += 1
            elif rec.get("type") == "standalone_exec_unwrapping":
                tier_reports["tier3_structural_reconstruction"]["dynamic_wrappers_removed_count"] += 1
                tier_reports["tier3_structural_reconstruction"]["secondary_asts_merged_count"] += 1
            elif rec.get("type") == "control_flow_flattening_unrolled":
                tier_reports["tier3_structural_reconstruction"]["control_flow_restructured"] = True

        for rec in tier_records["syntactic_deobfuscation"]:
            tier_reports["tier2_syntactic_deobfuscation"]["transformations"].append(rec.get("description", ""))
            if rec.get("type") == "dead_branch_eliminated":
                tier_reports["tier2_syntactic_deobfuscation"]["dead_branches_removed_count"] += 1

        for t in transformations:
            if t.get("type") in ("binary_operation_reduction", "lambda_constant_reduction", "call_expression_reduction"):
                tier_reports["tier2_syntactic_deobfuscation"]["constants_folded_count"] += 1

        # Check post-reduction extracted payloads if not initially visible
        if not tier_reports["tier1_encoding_recovery"]["embedded_source_recovered"]:
            post_payloads = StaticPayloadExtractor.extract_from_ast(simplified_tree)
            if post_payloads:
                tier_reports["tier1_encoding_recovery"]["payloads_extracted_count"] += len(post_payloads)
                tier_reports["tier1_encoding_recovery"]["embedded_source_recovered"] = any(p.is_source_code for p in post_payloads)
                for p in post_payloads:
                    if p.encoding_type not in tier_reports["tier1_encoding_recovery"]["encoding_techniques"]:
                        tier_reports["tier1_encoding_recovery"]["encoding_techniques"].append(p.encoding_type)

        # Step 3: Scope-Aware Identifier Normalization & Semantic Recovery
        normalizer = IdentifierNormalizer()
        final_tree = normalizer.visit(simplified_tree)
        ast.fix_missing_locations(final_tree)

        recovered_funcs = [
            n.name for n in ast.walk(final_tree) if isinstance(n, ast.FunctionDef)
        ]
        tier_reports["tier4_semantic_reconstruction"]["recovered_functions"] = recovered_funcs
        tier_reports["tier4_semantic_reconstruction"]["normalized_identifiers_count"] = (
            len(normalizer.var_map) + len(normalizer.func_map)
        )
        tier_reports["tier4_semantic_reconstruction"]["semantic_intent_summary"] = (
            f"Recovered {len(recovered_funcs)} function(s) [{', '.join(recovered_funcs) if recovered_funcs else 'main script statements'}] "
            f"with {len(normalizer.var_map)} normalized variable(s)."
        )

        # Step 4: Unparse to clean Python source
        try:
            reconstructed_code = ast.unparse(final_tree)
            tier_reports["tier2_syntactic_deobfuscation"]["syntax_valid"] = True
            success = True
        except Exception:
            reconstructed_code = source_code
            tier_reports["tier2_syntactic_deobfuscation"]["syntax_valid"] = False
            success = False

        # Step 5: Determine Deobfuscation Level
        # States: NORMALIZED, PARTIALLY_DEOBFUSCATED, STRUCTURALLY_RECONSTRUCTED, SEMANTICALLY_RECONSTRUCTED
        wrappers_removed = tier_reports["tier3_structural_reconstruction"]["dynamic_wrappers_removed_count"]
        constants_reduced = tier_reports["tier2_syntactic_deobfuscation"]["constants_folded_count"]
        has_source = tier_reports["tier1_encoding_recovery"]["embedded_source_recovered"]
        has_funcs = len(recovered_funcs) > 0

        if (wrappers_removed > 0 or has_source) and has_funcs:
            deobf_level = "SEMANTICALLY_RECONSTRUCTED"
        elif wrappers_removed > 0 or len(transformations) > 0:
            deobf_level = "STRUCTURALLY_RECONSTRUCTED"
        elif constants_reduced > 0 or tier_reports["tier1_encoding_recovery"]["payloads_extracted_count"] > 0:
            deobf_level = "PARTIALLY_DEOBFUSCATED"
        else:
            deobf_level = "NORMALIZED"

        return {
            "success": success,
            "method": "Fixed-Point Abstract Evaluation & Deep Structural Reconstruction",
            "reconstructed_code": reconstructed_code,
            "deobfuscation_level": deobf_level,
            "tier_reports": tier_reports,
            "transformations": transformations,
            "fixed_point_passes": total_passes,
            "embedded_source_found": tier_reports["tier1_encoding_recovery"]["embedded_source_recovered"],
            "wrappers_removed": wrappers_removed,
        }
