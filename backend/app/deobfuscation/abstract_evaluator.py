"""
Restricted Abstract Evaluator & Abstract Interpretation Domain.
Evaluates deterministic expressions statically without executing arbitrary code.

Abstract Domain:
- KNOWN(value): Fully determined static value (primitive or container)
- UNKNOWN(reason): Value depends on runtime state, inputs, or unsupported construct
- CONFLICT(reason): Conflicting branch assumptions or undefined state
- CALLABLE_REF(name): Symbolic reference to a function (e.g. chr, ord, exec, eval)

Strict Invariant: No untrusted Python code is ever executed in the runtime environment.
"""

import ast
import base64
import re
from typing import Dict, Any, List, Optional, Tuple, Union, Callable, Set


class AbstractValue:
    """Represents a value in the abstract interpretation domain."""

    def __init__(self, kind: str, value: Any = None, reason: str = ""):
        self.kind = kind  # "KNOWN", "UNKNOWN", "CONFLICT", "CALLABLE_REF"
        self.value = value
        self.reason = reason

    @classmethod
    def known(cls, val: Any) -> "AbstractValue":
        return cls("KNOWN", value=val)

    @classmethod
    def unknown(cls, reason: str = "runtime_dependent") -> "AbstractValue":
        return cls("UNKNOWN", reason=reason)

    @classmethod
    def conflict(cls, reason: str = "conflicting_branches") -> "AbstractValue":
        return cls("CONFLICT", reason=reason)

    @classmethod
    def callable_ref(cls, name: str) -> "AbstractValue":
        return cls("CALLABLE_REF", value=name)

    @property
    def is_known(self) -> bool:
        return self.kind == "KNOWN"

    @property
    def is_unknown(self) -> bool:
        return self.kind == "UNKNOWN"

    @property
    def is_callable_ref(self) -> bool:
        return self.kind == "CALLABLE_REF"

    def __repr__(self) -> str:
        if self.kind == "KNOWN":
            return f"KNOWN({repr(self.value)})"
        elif self.kind == "CALLABLE_REF":
            return f"CALLABLE_REF({self.value})"
        else:
            return f"{self.kind}({self.reason})"


class RestrictedAbstractEvaluator:
    """
    Restricted Abstract Interpreter.
    Statically interprets AST nodes with localized lexical scope environments.
    """

    MAX_COLLECTION_SIZE = 10000
    MAX_LOOP_ITERATIONS = 2000
    MAX_STRING_LEN = 100000

    # Safe deterministic builtins
    SAFE_BUILTIN_FUNCS = {
        "chr", "ord", "int", "str", "bytes", "bytearray", "len",
        "range", "list", "tuple", "dict", "set", "bool", "hex",
        "oct", "bin", "abs", "min", "max", "sum"
    }

    # Functional references that are analyzed structurally, never executed
    SPECIAL_DISPATCH_FUNCS = {"exec", "eval", "compile"}

    @classmethod
    def evaluate(cls, node: ast.AST, env: Optional[Dict[str, AbstractValue]] = None) -> AbstractValue:
        """Evaluates an AST node in the given environment."""
        env = env or {}

        # 1. Constants & Literals
        if isinstance(node, ast.Constant):
            return AbstractValue.known(node.value)

        # 2. Variable Names
        if isinstance(node, ast.Name):
            name = node.id
            if name in env:
                return env[name]
            # Check built-in functions
            if name in cls.SAFE_BUILTIN_FUNCS or name in cls.SPECIAL_DISPATCH_FUNCS:
                return AbstractValue.callable_ref(name)
            if name == "True":
                return AbstractValue.known(True)
            if name == "False":
                return AbstractValue.known(False)
            if name == "None":
                return AbstractValue.known(None)
            return AbstractValue.unknown(f"free_variable_{name}")

        # 3. Containers: List, Tuple, Set, Dict
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            elements = []
            for elt in node.elts:
                res = cls.evaluate(elt, env)
                if not res.is_known:
                    # If any element is not known, container is unknown
                    return res
                elements.append(res.value)
            if isinstance(node, ast.Tuple):
                return AbstractValue.known(tuple(elements))
            elif isinstance(node, ast.Set):
                return AbstractValue.known(set(elements))
            else:
                return AbstractValue.known(elements)

        if isinstance(node, ast.Dict):
            d = {}
            for k, v in zip(node.keys, node.values):
                if k is None:
                    return AbstractValue.unknown("dict_unpacking")
                k_res = cls.evaluate(k, env)
                v_res = cls.evaluate(v, env)
                if not (k_res.is_known and v_res.is_known):
                    return AbstractValue.unknown("unknown_dict_entry")
                try:
                    d[k_res.value] = v_res.value
                except TypeError:
                    return AbstractValue.unknown("unhashable_dict_key")
            return AbstractValue.known(d)

        # 4. Binary Operations
        if isinstance(node, ast.BinOp):
            return cls._eval_binop(node, env)

        # 5. Unary Operations
        if isinstance(node, ast.UnaryOp):
            return cls._eval_unaryop(node, env)

        # 6. Subscript & Slicing
        if isinstance(node, ast.Subscript):
            return cls._eval_subscript(node, env)

        # 7. Function Calls / Method Invocations
        if isinstance(node, ast.Call):
            return cls._eval_call(node, env)

        # 8. Generator Expressions & List Comprehensions
        if isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp)):
            return cls._eval_comprehension(node, env)

        # 9. Formatted Values & JoinedStr (f-strings)
        if isinstance(node, ast.JoinedStr):
            parts = []
            for val_node in node.values:
                res = cls.evaluate(val_node, env)
                if not res.is_known:
                    return res
                parts.append(str(res.value))
            return AbstractValue.known("".join(parts))

        if isinstance(node, ast.FormattedValue):
            val_res = cls.evaluate(node.value, env)
            if val_res.is_known:
                return AbstractValue.known(str(val_res.value))
            return val_res

        # 10. Lambdas (as objects)
        if isinstance(node, ast.Lambda):
            return AbstractValue.callable_ref("<lambda>")

        return AbstractValue.unknown(f"unsupported_node_{type(node).__name__}")

    @classmethod
    def _eval_binop(cls, node: ast.BinOp, env: Dict[str, AbstractValue]) -> AbstractValue:
        left = cls.evaluate(node.left, env)
        right = cls.evaluate(node.right, env)

        if not (left.is_known and right.is_known):
            return AbstractValue.unknown("non_static_operands")

        l_val, r_val = left.value, right.value
        op = node.op

        try:
            # Arithmetic & String Concat
            if isinstance(op, ast.Add):
                if isinstance(l_val, (str, bytes)) and isinstance(r_val, (str, bytes)):
                    if type(l_val) == type(r_val):
                        res = l_val + r_val
                        if len(res) <= cls.MAX_STRING_LEN:
                            return AbstractValue.known(res)
                elif isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)):
                    return AbstractValue.known(l_val + r_val)
                elif isinstance(l_val, list) and isinstance(r_val, list):
                    return AbstractValue.known(l_val + r_val)
                elif isinstance(l_val, tuple) and isinstance(r_val, tuple):
                    return AbstractValue.known(l_val + r_val)

            elif isinstance(op, ast.Sub) and isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)):
                return AbstractValue.known(l_val - r_val)

            elif isinstance(op, ast.Mult):
                if isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)):
                    return AbstractValue.known(l_val * r_val)
                if isinstance(l_val, (str, bytes, list, tuple)) and isinstance(r_val, int) and 0 <= r_val <= 1000:
                    return AbstractValue.known(l_val * r_val)
                if isinstance(r_val, (str, bytes, list, tuple)) and isinstance(l_val, int) and 0 <= l_val <= 1000:
                    return AbstractValue.known(r_val * l_val)

            elif isinstance(op, ast.FloorDiv) and isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)) and r_val != 0:
                return AbstractValue.known(l_val // r_val)

            elif isinstance(op, ast.Div) and isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)) and r_val != 0:
                return AbstractValue.known(l_val / r_val)

            elif isinstance(op, ast.Mod):
                if isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)) and r_val != 0:
                    return AbstractValue.known(l_val % r_val)
                if isinstance(l_val, str):
                    return AbstractValue.known(l_val % r_val)

            elif isinstance(op, ast.Pow) and isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)) and 0 <= r_val <= 100:
                return AbstractValue.known(l_val ** r_val)

            # Bitwise operations (Crucial for XOR obfuscation!)
            elif isinstance(op, ast.BitXor) and isinstance(l_val, int) and isinstance(r_val, int):
                return AbstractValue.known(l_val ^ r_val)

            elif isinstance(op, ast.BitOr) and isinstance(l_val, int) and isinstance(r_val, int):
                return AbstractValue.known(l_val | r_val)

            elif isinstance(op, ast.BitAnd) and isinstance(l_val, int) and isinstance(r_val, int):
                return AbstractValue.known(l_val & r_val)

            elif isinstance(op, ast.LShift) and isinstance(l_val, int) and isinstance(r_val, int) and 0 <= r_val <= 64:
                return AbstractValue.known(l_val << r_val)

            elif isinstance(op, ast.RShift) and isinstance(l_val, int) and isinstance(r_val, int) and 0 <= r_val <= 64:
                return AbstractValue.known(l_val >> r_val)

        except Exception as e:
            return AbstractValue.unknown(f"binop_eval_error_{str(e)}")

        return AbstractValue.unknown("unsupported_binop")

    @classmethod
    def _eval_unaryop(cls, node: ast.UnaryOp, env: Dict[str, AbstractValue]) -> AbstractValue:
        operand = cls.evaluate(node.operand, env)
        if not operand.is_known:
            return operand

        val = operand.value
        op = node.op

        try:
            if isinstance(op, ast.USub) and isinstance(val, (int, float)):
                return AbstractValue.known(-val)
            elif isinstance(op, ast.UAdd) and isinstance(val, (int, float)):
                return AbstractValue.known(+val)
            elif isinstance(op, ast.Invert) and isinstance(val, int):
                return AbstractValue.known(~val)
            elif isinstance(op, ast.Not):
                return AbstractValue.known(not val)
        except Exception as e:
            return AbstractValue.unknown(f"unaryop_eval_error_{str(e)}")

        return AbstractValue.unknown("unsupported_unaryop")

    @classmethod
    def _eval_subscript(cls, node: ast.Subscript, env: Dict[str, AbstractValue]) -> AbstractValue:
        val_res = cls.evaluate(node.value, env)
        if not val_res.is_known:
            return val_res

        container = val_res.value

        # Slice or Index
        if isinstance(node.slice, ast.Slice):
            lower_res = cls.evaluate(node.slice.lower, env) if node.slice.lower else AbstractValue.known(None)
            upper_res = cls.evaluate(node.slice.upper, env) if node.slice.upper else AbstractValue.known(None)
            step_res = cls.evaluate(node.slice.step, env) if node.slice.step else AbstractValue.known(None)

            if lower_res.is_known and upper_res.is_known and step_res.is_known:
                try:
                    s = slice(lower_res.value, upper_res.value, step_res.value)
                    return AbstractValue.known(container[s])
                except Exception as e:
                    return AbstractValue.unknown(f"slice_error_{str(e)}")
        else:
            idx_res = cls.evaluate(node.slice, env)
            if idx_res.is_known:
                try:
                    return AbstractValue.known(container[idx_res.value])
                except Exception as e:
                    return AbstractValue.unknown(f"index_error_{str(e)}")

        return AbstractValue.unknown("unresolved_subscript")

    @classmethod
    def _eval_call(cls, node: ast.Call, env: Dict[str, AbstractValue]) -> AbstractValue:
        # Case A: (lambda ...)(args) -> Direct Lambda Invocation
        if isinstance(node.func, ast.Lambda):
            return cls._eval_lambda_call(node.func, node.args, env)

        # Case B: Direct function call by Name (chr, ord, int, bytes.fromhex, b64decode, etc.)
        func_res = cls.evaluate(node.func, env)

        # If func evaluates to a lambda from env
        if isinstance(node.func, ast.Name) and func_res.is_callable_ref and func_res.value in env:
            cand = env[func_res.value]
            if isinstance(cand.value, ast.Lambda):
                return cls._eval_lambda_call(cand.value, node.args, env)

        # Evaluate call arguments
        evaluated_args = [cls.evaluate(arg, env) for arg in node.args]

        # Check method calls (e.g. "".join(...), x.decode(), bytes.fromhex(...))
        if isinstance(node.func, ast.Attribute):
            obj_res = cls.evaluate(node.func.value, env)
            attr = node.func.attr

            # 1. "".join(generator / list)
            if attr == "join" and obj_res.is_known and isinstance(obj_res.value, (str, bytes)):
                sep = obj_res.value
                if evaluated_args and evaluated_args[0].is_known:
                    seq = evaluated_args[0].value
                    if isinstance(seq, (list, tuple)):
                        try:
                            if isinstance(sep, str):
                                res_str = sep.join(str(item) for item in seq)
                            else:
                                res_str = sep.join(bytes(item) if isinstance(item, (bytes, bytearray)) else bytes([item]) for item in seq)
                            return AbstractValue.known(res_str)
                        except Exception as e:
                            return AbstractValue.unknown(f"join_error_{str(e)}")

            # 2. bytes.fromhex("...")
            if attr == "fromhex" and (isinstance(node.func.value, ast.Name) and node.func.value.id in ("bytes", "bytearray")):
                if evaluated_args and evaluated_args[0].is_known:
                    arg_val = evaluated_args[0].value
                    try:
                        hex_str = arg_val.decode("utf-8") if isinstance(arg_val, bytes) else str(arg_val)
                        hex_clean = re.sub(r"\s+", "", hex_str)
                        return AbstractValue.known(bytes.fromhex(hex_clean))
                    except Exception as e:
                        return AbstractValue.unknown(f"fromhex_error_{str(e)}")

            # 3. .decode("utf-8") / .encode("utf-8")
            if attr == "decode" and obj_res.is_known and isinstance(obj_res.value, (bytes, bytearray)):
                encoding = "utf-8"
                if evaluated_args and evaluated_args[0].is_known:
                    encoding = str(evaluated_args[0].value)
                try:
                    return AbstractValue.known(bytes(obj_res.value).decode(encoding, errors="replace"))
                except Exception as e:
                    return AbstractValue.unknown(f"decode_error_{str(e)}")

            if attr == "encode" and obj_res.is_known and isinstance(obj_res.value, str):
                encoding = "utf-8"
                if evaluated_args and evaluated_args[0].is_known:
                    encoding = str(evaluated_args[0].value)
                try:
                    return AbstractValue.known(obj_res.value.encode(encoding))
                except Exception as e:
                    return AbstractValue.unknown(f"encode_error_{str(e)}")

            # 4. base64 decoding methods (base64.b64decode, etc.)
            if isinstance(node.func.value, ast.Name) and node.func.value.id in ("base64", "_b64", "_base64"):
                return cls._eval_base64(attr, evaluated_args)

        # Check standalone functions: chr, ord, int, str, bytes, b64decode
        if func_res.is_callable_ref:
            fname = func_res.value

            if fname == "chr" and evaluated_args and evaluated_args[0].is_known:
                val = evaluated_args[0].value
                if isinstance(val, int) and 0 <= val <= 0x10FFFF:
                    return AbstractValue.known(chr(val))

            if fname == "ord" and evaluated_args and evaluated_args[0].is_known:
                val = evaluated_args[0].value
                if isinstance(val, (str, bytes)) and len(val) == 1:
                    return AbstractValue.known(ord(val))

            if fname == "int" and evaluated_args and evaluated_args[0].is_known:
                try:
                    return AbstractValue.known(int(evaluated_args[0].value))
                except Exception:
                    pass

            if fname == "str" and evaluated_args and evaluated_args[0].is_known:
                return AbstractValue.known(str(evaluated_args[0].value))

            if fname in ("bytes", "bytearray") and evaluated_args and evaluated_args[0].is_known:
                val = evaluated_args[0].value
                try:
                    if isinstance(val, (list, tuple)):
                        return AbstractValue.known(bytes(int(x) & 0xFF for x in val))
                    elif isinstance(val, str):
                        return AbstractValue.known(val.encode("utf-8"))
                except Exception:
                    pass

            if fname in ("b64decode", "b32decode", "b85decode", "a85decode"):
                return cls._eval_base64(fname, evaluated_args)

        return AbstractValue.unknown("unresolved_call")

    @classmethod
    def _eval_base64(cls, func_name: str, evaluated_args: List[AbstractValue]) -> AbstractValue:
        if not evaluated_args or not evaluated_args[0].is_known:
            return AbstractValue.unknown("base64_unknown_input")

        raw = evaluated_args[0].value
        raw_bytes = raw if isinstance(raw, (bytes, bytearray)) else str(raw).encode("utf-8")

        try:
            if func_name in ("b64decode", "base64.b64decode"):
                return AbstractValue.known(base64.b64decode(raw_bytes))
            elif func_name in ("b32decode", "base64.b32decode"):
                return AbstractValue.known(base64.b32decode(raw_bytes))
            elif func_name in ("b85decode", "base64.b85decode"):
                return AbstractValue.known(base64.b85decode(raw_bytes))
            elif func_name in ("a85decode", "base64.a85decode"):
                return AbstractValue.known(base64.a85decode(raw_bytes))
        except Exception as e:
            return AbstractValue.unknown(f"base64_decode_error_{str(e)}")

        return AbstractValue.unknown("unknown_base64_function")

    @classmethod
    def _eval_comprehension(cls, node: Union[ast.GeneratorExp, ast.ListComp, ast.SetComp], env: Dict[str, AbstractValue]) -> AbstractValue:
        """
        Interprets generator / list comprehension expressions statically over known collections.
        e.g.: (chr(c ^ 42) for c in [82, 88, 83, ...])
        """
        if not node.generators:
            return AbstractValue.unknown("empty_generators")

        # For simplicity and safety, handle standard single generator
        gen = node.generators[0]
        iter_res = cls.evaluate(gen.iter, env)
        if not iter_res.is_known or not isinstance(iter_res.value, (list, tuple, str, bytes, range, set)):
            return AbstractValue.unknown("generator_iter_not_statically_known")

        collection = list(iter_res.value)
        if len(collection) > cls.MAX_LOOP_ITERATIONS:
            return AbstractValue.unknown("generator_exceeds_max_iterations")

        # Unpack target variable name(s)
        target = gen.target
        target_names = []
        if isinstance(target, ast.Name):
            target_names = [target.id]
        elif isinstance(target, (ast.Tuple, ast.List)):
            target_names = [elt.id for elt in target.elts if isinstance(elt, ast.Name)]

        results = []
        for item in collection:
            sub_env = dict(env)
            if len(target_names) == 1:
                sub_env[target_names[0]] = AbstractValue.known(item)
            elif len(target_names) > 1 and isinstance(item, (list, tuple)) and len(item) == len(target_names):
                for name, val in zip(target_names, item):
                    sub_env[name] = AbstractValue.known(val)

            # Evaluate generator filter conditions
            passed_filters = True
            for if_expr in gen.ifs:
                if_res = cls.evaluate(if_expr, sub_env)
                if not if_res.is_known:
                    return AbstractValue.unknown("generator_if_not_statically_known")
                if not bool(if_res.value):
                    passed_filters = False
                    break

            if not passed_filters:
                continue

            # Evaluate element expression
            elt_res = cls.evaluate(node.elt, sub_env)
            if not elt_res.is_known:
                return AbstractValue.unknown("generator_element_not_statically_known")
            results.append(elt_res.value)

        if isinstance(node, ast.SetComp):
            return AbstractValue.known(set(results))
        else:
            return AbstractValue.known(results)

    @classmethod
    def _eval_lambda_call(cls, lambda_node: ast.Lambda, arg_nodes: List[ast.AST], env: Dict[str, AbstractValue]) -> AbstractValue:
        """
        Evaluates lambda invocation with statically substituted arguments.
        (lambda _, __, ___: ...)(exec, [...], chr)
        """
        param_names = [arg.arg for arg in lambda_node.args.args]
        if len(param_names) != len(arg_nodes):
            return AbstractValue.unknown("lambda_arg_mismatch")

        sub_env = dict(env)
        for name, arg_node in zip(param_names, arg_nodes):
            arg_val = cls.evaluate(arg_node, env)
            sub_env[name] = arg_val

        # Evaluate body in sub_env
        return cls.evaluate(lambda_node.body, sub_env)
