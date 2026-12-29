"""
Static Expression Reducer & Higher-Order Lambda Normalizer.
Transforms AST expressions to reduced form via Restricted Abstract Evaluation.
Records fine-grained provenance records for every transformation.
"""

import ast
from typing import Dict, Any, List, Optional, Tuple, Set

from backend.app.deobfuscation.abstract_evaluator import (
    AbstractValue,
    RestrictedAbstractEvaluator,
)


class TransformationRecord:
    """Record of an expression reduction or simplification step."""
    def __init__(
        self,
        transformation_type: str,
        before_str: str,
        after_str: str,
        line: int = 1,
        column: int = 0,
        confidence: float = 1.0,
        reason: str = "all operands statically known",
    ):
        self.transformation_type = transformation_type
        self.before_str = before_str
        self.after_str = after_str
        self.line = line
        self.column = column
        self.confidence = confidence
        self.reason = reason

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.transformation_type,
            "before": self.before_str[:120],
            "after": self.after_str[:120],
            "source_location": {
                "line": self.line,
                "column": self.column,
            },
            "confidence": self.confidence,
            "reason": self.reason,
        }


class ExpressionReducingTransformer(ast.NodeTransformer):
    """
    Walks AST bottom-up, evaluating and replacing statically deterministic subtrees
    with evaluated literals or simplified dispatch calls.
    """

    def __init__(self, initial_env: Optional[Dict[str, AbstractValue]] = None):
        super().__init__()
        self.env: Dict[str, AbstractValue] = dict(initial_env or {})
        self.transformations: List[TransformationRecord] = []
        self.changes_made = 0

    def _record(self, t_type: str, before_node: ast.AST, after_node: ast.AST, reason: str):
        self.changes_made += 1
        before_str = ast.unparse(before_node) if hasattr(ast, "unparse") else str(type(before_node).__name__)
        after_str = ast.unparse(after_node) if hasattr(ast, "unparse") else str(type(after_node).__name__)
        lineno = getattr(before_node, "lineno", 1)
        col = getattr(before_node, "col_offset", 0)
        self.transformations.append(
            TransformationRecord(
                transformation_type=t_type,
                before_str=before_str,
                after_str=after_str,
                line=lineno,
                column=col,
                confidence=1.0,
                reason=reason,
            )
        )

    def visit_Assign(self, node: ast.Assign) -> ast.AST:
        # First visit the value
        self.generic_visit(node)

        # Track single variable constant assignments in scope environment
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            var_name = node.targets[0].id
            res = RestrictedAbstractEvaluator.evaluate(node.value, self.env)
            if res.is_known or res.is_callable_ref:
                self.env[var_name] = res

        return node

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        res = RestrictedAbstractEvaluator.evaluate(node, self.env)
        if res.is_known and isinstance(res.value, (int, float, str, bytes, bool)):
            new_node = ast.Constant(value=res.value)
            ast.copy_location(new_node, node)
            self._record("binary_operation_reduction", node, new_node, f"Statically computed {type(node.op).__name__} operation")
            return new_node
        return node

    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.AST:
        self.generic_visit(node)
        res = RestrictedAbstractEvaluator.evaluate(node, self.env)
        if res.is_known and isinstance(res.value, (int, float, bool)):
            new_node = ast.Constant(value=res.value)
            ast.copy_location(new_node, node)
            self._record("unary_operation_reduction", node, new_node, f"Statically computed {type(node.op).__name__} operation")
            return new_node
        return node

    def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
        self.generic_visit(node)
        res = RestrictedAbstractEvaluator.evaluate(node, self.env)
        if res.is_known and isinstance(res.value, (int, float, str, bytes, bool)):
            new_node = ast.Constant(value=res.value)
            ast.copy_location(new_node, node)
            self._record("subscript_indexing_reduction", node, new_node, "Statically evaluated constant index/slice")
            return new_node
        return node

    def visit_Call(self, node: ast.Call) -> ast.AST:
        # First visit children
        self.generic_visit(node)

        # Case 1: Lambda invocation: (lambda p1, p2: body)(arg1, arg2)
        if isinstance(node.func, ast.Lambda):
            lambda_node = node.func
            params = [a.arg for a in lambda_node.args.args]
            args = node.args

            if len(params) == len(args):
                # Build sub environment with evaluated arguments
                sub_env = dict(self.env)
                for p, arg in zip(params, args):
                    arg_val = RestrictedAbstractEvaluator.evaluate(arg, self.env)
                    sub_env[p] = arg_val

                # Evaluate lambda body
                body_val = RestrictedAbstractEvaluator.evaluate(lambda_node.body, sub_env)

                # If body evaluated to a KNOWN constant value, replace entire call with literal!
                if body_val.is_known and isinstance(body_val.value, (int, float, str, bytes, bool, list, tuple, dict)):
                    new_node = ast.Constant(value=body_val.value)
                    ast.copy_location(new_node, node)
                    self._record("lambda_constant_reduction", node, new_node, "Statically evaluated lambda expression to constant")
                    return new_node

                # Check if lambda body is higher-order execution dispatch: _("...") where _ is exec/eval
                if isinstance(lambda_node.body, ast.Call):
                    inner_call = lambda_node.body
                    # Check func name in sub_env
                    if isinstance(inner_call.func, ast.Name) and inner_call.func.id in sub_env:
                        target_func_val = sub_env[inner_call.func.id]
                        if target_func_val.is_callable_ref and target_func_val.value in ("exec", "eval", "compile"):
                            # Evaluate argument payload passed to exec
                            evaluated_inner_args = []
                            for inner_arg in inner_call.args:
                                inner_arg_val = RestrictedAbstractEvaluator.evaluate(inner_arg, sub_env)
                                if inner_arg_val.is_known:
                                    evaluated_inner_args.append(ast.Constant(value=inner_arg_val.value))
                                else:
                                    evaluated_inner_args.append(inner_arg)

                            # Reconstruct clean call: exec(evaluated_payload)
                            new_call = ast.Call(
                                func=ast.Name(id=target_func_val.value, ctx=ast.Load()),
                                args=evaluated_inner_args,
                                keywords=[],
                            )
                            ast.copy_location(new_call, node)
                            self._record(
                                "higher_order_lambda_dispatch",
                                node,
                                new_call,
                                f"Resolved lambda arguments and inlined {target_func_val.value}() dispatch"
                            )
                            return new_call

        # Case 2: Standard call (e.g. ''.join(...), chr(...), bytes.fromhex(...), b64decode(...))
        res = RestrictedAbstractEvaluator.evaluate(node, self.env)
        if res.is_known and isinstance(res.value, (int, float, str, bytes, bool)):
            new_node = ast.Constant(value=res.value)
            ast.copy_location(new_node, node)
            self._record("call_expression_reduction", node, new_node, "Statically evaluated deterministic function/method call")
            return new_node

        return node

    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> ast.AST:
        self.generic_visit(node)
        # Note: Generator expressions are usually reduced when enclosed inside Call (like ''.join)
        return node

    def visit_ListComp(self, node: ast.ListComp) -> ast.AST:
        self.generic_visit(node)
        res = RestrictedAbstractEvaluator.evaluate(node, self.env)
        if res.is_known and isinstance(res.value, list):
            elts = [ast.Constant(value=x) for x in res.value]
            new_node = ast.List(elts=elts, ctx=ast.Load())
            ast.copy_location(new_node, node)
            self._record("list_comprehension_reduction", node, new_node, "Statically evaluated list comprehension")
            return new_node
        return node
