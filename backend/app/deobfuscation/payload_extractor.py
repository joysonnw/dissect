"""
Static (Zero-Execution) Recursive Payload Extraction Engine.
Safely extracts and decodes embedded constant expressions containing source code:
- bytes.fromhex(...)
- base64.b64decode(...), b32decode(...), b85decode(...), a85decode(...)
- bytes([...]).decode(...), bytearray([...])
- chr(...), ord(...)
- String concatenation and joins
- Escaped strings (hex / unicode)
- Constant arithmetic and XOR folding

Strict Invariant: No untrusted code is ever executed or evaluated dynamically.
"""

import ast
import base64
import re
from typing import Dict, Any, List, Optional, Tuple, Union


class SafeStaticEvaluator:
    """
    Evaluates pure constant expressions without calling eval() or exec().
    Only supports deterministic, safe primitive operations.
    """

    @classmethod
    def evaluate_node(cls, node: ast.AST) -> Tuple[bool, Any]:
        """
        Attempts to statically evaluate an AST node into a Python primitive (str, bytes, int, list, dict).
        Returns (success: bool, value: Any).
        """
        if isinstance(node, ast.Constant):
            return True, node.value

        # List / Tuple literals
        if isinstance(node, (ast.List, ast.Tuple)):
            elements = []
            for elt in node.elts:
                ok, val = cls.evaluate_node(elt)
                if not ok:
                    return False, None
                elements.append(val)
            return True, (tuple(elements) if isinstance(node, ast.Tuple) else elements)

        # Dict literals
        if isinstance(node, ast.Dict):
            d = {}
            for k, v in zip(node.keys, node.values):
                if k is None:
                    return False, None
                k_ok, k_val = cls.evaluate_node(k)
                v_ok, v_val = cls.evaluate_node(v)
                if not (k_ok and v_ok):
                    return False, None
                d[k_val] = v_val
            return True, d

        # Binary operations (string concat, byte concat, arithmetic, XOR)
        if isinstance(node, ast.BinOp):
            l_ok, l_val = cls.evaluate_node(node.left)
            r_ok, r_val = cls.evaluate_node(node.right)
            if l_ok and r_ok:
                try:
                    if isinstance(node.op, ast.Add):
                        return True, l_val + r_val
                    elif isinstance(node.op, ast.Sub) and isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)):
                        return True, l_val - r_val
                    elif isinstance(node.op, ast.Mult):
                        if isinstance(l_val, (int, float)) and isinstance(r_val, (int, float)):
                            return True, l_val * r_val
                        if isinstance(l_val, (str, bytes)) and isinstance(r_val, int) and 0 <= r_val <= 10000:
                            return True, l_val * r_val
                    elif isinstance(node.op, ast.BitXor) and isinstance(l_val, int) and isinstance(r_val, int):
                        return True, l_val ^ r_val
                    elif isinstance(node.op, ast.BitOr) and isinstance(l_val, int) and isinstance(r_val, int):
                        return True, l_val | r_val
                    elif isinstance(node.op, ast.BitAnd) and isinstance(l_val, int) and isinstance(r_val, int):
                        return True, l_val & r_val
                except Exception:
                    return False, None

        # Unary operations (e.g. -1, ~x)
        if isinstance(node, ast.UnaryOp):
            ok, val = cls.evaluate_node(node.operand)
            if ok:
                try:
                    if isinstance(node.op, ast.USub) and isinstance(val, (int, float)):
                        return True, -val
                    elif isinstance(node.op, ast.UAdd) and isinstance(val, (int, float)):
                        return True, +val
                    elif isinstance(node.op, ast.Invert) and isinstance(val, int):
                        return True, ~val
                except Exception:
                    return False, None

        # Call expressions: safe functions (bytes.fromhex, b64decode, chr, bytes, bytearray, decode, join)
        if isinstance(node, ast.Call):
            return cls._evaluate_call(node)

        return False, None

    @classmethod
    def _evaluate_call(cls, node: ast.Call) -> Tuple[bool, Any]:
        """Statically evaluates known deterministic decoding calls."""
        # Method calls: x.decode(...), ''.join(...)
        if isinstance(node.func, ast.Attribute):
            obj_ok, obj_val = cls.evaluate_node(node.func.value)
            attr = node.func.attr

            # .decode("utf-8")
            if attr == "decode" and obj_ok and isinstance(obj_val, (bytes, bytearray)):
                encoding = "utf-8"
                if node.args:
                    arg_ok, arg_val = cls.evaluate_node(node.args[0])
                    if arg_ok and isinstance(arg_val, str):
                        encoding = arg_val
                try:
                    return True, bytes(obj_val).decode(encoding, errors="replace")
                except Exception:
                    return False, None

            # .encode("utf-8")
            if attr == "encode" and obj_ok and isinstance(obj_val, str):
                encoding = "utf-8"
                if node.args:
                    arg_ok, arg_val = cls.evaluate_node(node.args[0])
                    if arg_ok and isinstance(arg_val, str):
                        encoding = arg_val
                try:
                    return True, obj_val.encode(encoding)
                except Exception:
                    return False, None

            # ''.join([...])
            if attr == "join" and obj_ok and isinstance(obj_val, str) and node.args:
                seq_ok, seq_val = cls.evaluate_node(node.args[0])
                if seq_ok and isinstance(seq_val, (list, tuple)):
                    try:
                        return True, obj_val.join(str(x) for x in seq_val)
                    except Exception:
                        return False, None

            # bytes.fromhex("...")
            if attr == "fromhex" and isinstance(node.func.value, ast.Name) and node.func.value.id in ("bytes", "bytearray"):
                if node.args:
                    arg_ok, arg_val = cls.evaluate_node(node.args[0])
                    if arg_ok:
                        try:
                            hex_str = arg_val.decode("utf-8") if isinstance(arg_val, bytes) else str(arg_val)
                            # Remove spaces/newlines
                            hex_clean = re.sub(r"\s+", "", hex_str)
                            return True, bytes.fromhex(hex_clean)
                        except Exception:
                            return False, None

            # base64.b64decode / b32decode / b85decode / a85decode
            if isinstance(node.func.value, ast.Name) and node.func.value.id in ("base64", "_base64", "_b64"):
                return cls._evaluate_base64_call(attr, node.args)

        # Standalone function calls: chr(65), ord('A'), bytes([...]), b64decode(...)
        if isinstance(node.func, ast.Name):
            fname = node.func.id

            if fname == "chr" and node.args:
                arg_ok, arg_val = cls.evaluate_node(node.args[0])
                if arg_ok and isinstance(arg_val, int) and 0 <= arg_val <= 0x10FFFF:
                    try:
                        return True, chr(arg_val)
                    except Exception:
                        return False, None

            if fname == "ord" and node.args:
                arg_ok, arg_val = cls.evaluate_node(node.args[0])
                if arg_ok and isinstance(arg_val, (str, bytes)) and len(arg_val) == 1:
                    try:
                        return True, ord(arg_val)
                    except Exception:
                        return False, None

            if fname in ("bytes", "bytearray") and node.args:
                arg_ok, arg_val = cls.evaluate_node(node.args[0])
                if arg_ok:
                    try:
                        if isinstance(arg_val, (list, tuple)):
                            return True, bytes(int(x) & 0xFF for x in arg_val)
                        elif isinstance(arg_val, str):
                            return True, arg_val.encode("utf-8")
                    except Exception:
                        return False, None

            if fname in ("b64decode", "b32decode", "b85decode", "a85decode"):
                return cls._evaluate_base64_call(fname, node.args)

        return False, None

    @classmethod
    def _evaluate_base64_call(cls, func_name: str, args: List[ast.AST]) -> Tuple[bool, Any]:
        """Decodes base64 variants safely."""
        if not args:
            return False, None
        arg_ok, arg_val = cls.evaluate_node(args[0])
        if not arg_ok:
            return False, None

        raw_bytes = arg_val if isinstance(arg_val, (bytes, bytearray)) else str(arg_val).encode("utf-8")
        try:
            if func_name == "b64decode":
                return True, base64.b64decode(raw_bytes)
            elif func_name == "b32decode":
                return True, base64.b32decode(raw_bytes)
            elif func_name == "b85decode":
                return True, base64.b85decode(raw_bytes)
            elif func_name == "a85decode":
                return True, base64.a85decode(raw_bytes)
        except Exception:
            pass
        return False, None


class StaticPayloadRecord:
    """Metadata record for an extracted payload."""
    def __init__(
        self,
        payload_id: str,
        layer_depth: int,
        encoding_type: str,
        original_expression: str,
        decoded_content: str,
        is_source_code: bool,
        ast_tree: Optional[ast.AST] = None,
        context_wrapper: Optional[str] = None,
    ):
        self.payload_id = payload_id
        self.layer_depth = layer_depth
        self.encoding_type = encoding_type
        self.original_expression = original_expression
        self.decoded_content = decoded_content
        self.is_source_code = is_source_code
        self.ast_tree = ast_tree
        self.context_wrapper = context_wrapper

    def to_dict(self) -> Dict[str, Any]:
        return {
            "payload_id": self.payload_id,
            "layer_depth": self.layer_depth,
            "encoding_type": self.encoding_type,
            "original_snippet": self.original_expression[:80] + ("..." if len(self.original_expression) > 80 else ""),
            "decoded_length": len(self.decoded_content),
            "is_source_code": self.is_source_code,
            "context_wrapper": self.context_wrapper,
            "decoded_preview": self.decoded_content[:120],
        }


class StaticPayloadExtractor:
    """
    Recursively inspects AST and extracts all statically recoverable encoded payloads.
    Distinguishes whether extracted payload is valid Python code or data.
    """

    @classmethod
    def is_valid_python_source(cls, text: str) -> Tuple[bool, Optional[ast.AST]]:
        """Checks if decoded string parses as non-empty valid Python AST."""
        if not text or not isinstance(text, str):
            return False, None
        stripped = text.strip()
        if len(stripped) < 3:
            return False, None
        try:
            tree = ast.parse(stripped)
            # If the AST has at least one statement (not just a solitary meaningless literal)
            if tree.body:
                return True, tree
        except SyntaxError:
            pass
        return False, None

    @classmethod
    def extract_from_ast(cls, tree: ast.AST, max_depth: int = 5) -> List[StaticPayloadRecord]:
        """
        Recursively walks AST to extract all embedded payloads.
        """
        records: List[StaticPayloadRecord] = []
        counter = 0

        def _scan_node(node: ast.AST, current_depth: int):
            nonlocal counter
            if current_depth > max_depth:
                return

            # Check for calls like bytes.fromhex, b64decode, chr, bytes, etc.
            if isinstance(node, ast.Call):
                ok, val = SafeStaticEvaluator.evaluate_node(node)
                if ok and val is not None:
                    # Convert bytes to str if possible
                    str_val = None
                    if isinstance(val, (bytes, bytearray)):
                        try:
                            str_val = bytes(val).decode("utf-8", errors="replace")
                        except Exception:
                            str_val = repr(val)
                    elif isinstance(val, str):
                        str_val = val

                    if str_val and len(str_val.strip()) > 0:
                        counter += 1
                        encoding = cls._detect_encoding_type(node)
                        orig_expr = ast.unparse(node) if hasattr(ast, "unparse") else "encoded_call"
                        is_code, inner_tree = cls.is_valid_python_source(str_val)
                        
                        rec = StaticPayloadRecord(
                            payload_id=f"payload_{counter}",
                            layer_depth=current_depth,
                            encoding_type=encoding,
                            original_expression=orig_expr,
                            decoded_content=str_val,
                            is_source_code=is_code,
                            ast_tree=inner_tree,
                        )
                        records.append(rec)

                        # If the inner payload is valid source code, recursively extract within it!
                        if is_code and inner_tree:
                            _scan_node(inner_tree, current_depth + 1)
                        # Do not re-traverse inner parts of the same decoded call at this level
                        return

            # Traverse child nodes
            for child in ast.iter_child_nodes(node):
                _scan_node(child, current_depth)

        _scan_node(tree, current_depth=1)
        return records

    @classmethod
    def _detect_encoding_type(cls, call_node: ast.Call) -> str:
        """Determines encoding classification string from call signature."""
        call_str = ast.unparse(call_node) if hasattr(ast, "unparse") else ""
        if "fromhex" in call_str:
            return "hex_bytes"
        if "b64decode" in call_str:
            return "base64"
        if "b32decode" in call_str:
            return "base32"
        if "b85decode" in call_str or "a85decode" in call_str:
            return "base85"
        if "chr(" in call_str:
            return "chr_ordinal_array"
        if "bytes([" in call_str or "bytearray([" in call_str:
            return "byte_int_array"
        if ".join(" in call_str:
            return "string_join_concat"
        return "constant_expression"
