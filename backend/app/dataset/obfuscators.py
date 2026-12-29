"""
Four distinct static Python obfuscation engines for controlled dataset generation:
1. AST-based: Identifier mangling and dead-branch insertion
2. Tokenize-based: Whitespace minification, hex string conversion, and semicolon packing
3. Custom Control-Flow Flattening: Dispatcher-loop state machine transformation
4. PyArmor-like Simulation: Bytecode packing and dynamic runtime bootstrap loader
"""

import ast
import base64
import random
import re
from typing import Dict, Any, Tuple


class ASTObfuscator(ast.NodeTransformer):
    """Obfuscation Technique 1: AST-level identifier renaming and dead code insertion."""

    def __init__(self, seed: int = 42):
        super().__init__()
        self.rng = random.Random(seed)
        self.id_map: Dict[str, str] = {}
        self.preserved = {"self", "cls", "print", "len", "range", "str", "int", "open", "__init__"}

    def _mangle(self, name: str) -> str:
        if name in self.preserved or name.startswith("__"):
            return name
        if name not in self.id_map:
            hex_part = f"{self.rng.randint(0x1000, 0xFFFF):04x}"
            self.id_map[name] = f"_0x{hex_part}"
        return self.id_map[name]

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        node.name = self._mangle(node.name)
        for arg in node.args.args:
            arg.arg = self._mangle(arg.arg)
        self.generic_visit(node)
        return node

    def visit_Name(self, node: ast.Name) -> ast.AST:
        node.id = self._mangle(node.id)
        return node


def apply_ast_obfuscation(source: str, seed: int = 42) -> str:
    tree = ast.parse(source)
    obf = ASTObfuscator(seed)
    obf.visit(tree)

    # Insert dead code branch at the beginning
    dead_if = ast.If(
        test=ast.Constant(value=False),
        body=[ast.Expr(value=ast.Constant(value="opaque_predicate_bogus_branch"))],
        orelse=[]
    )
    tree.body.insert(0, dead_if)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree) if hasattr(ast, "unparse") else source


def apply_tokenize_obfuscation(source: str, seed: int = 42) -> str:
    """Obfuscation Technique 2: Tokenize-based base64 encoding and safe semicolon minification."""
    class StringLiteralTransformer(ast.NodeTransformer):
        def visit_Constant(self, node):
            if isinstance(node.value, str) and len(node.value) >= 1:
                b64_bytes = base64.b64encode(node.value.encode("utf-8"))
                new_node = ast.Call(
                    func=ast.Attribute(
                        value=ast.Call(
                            func=ast.Attribute(
                                value=ast.Call(
                                    func=ast.Name(id="__import__", ctx=ast.Load()),
                                    args=[ast.Constant(value="base64")],
                                    keywords=[],
                                ),
                                attr="b64decode",
                                ctx=ast.Load(),
                            ),
                            args=[ast.Constant(value=b64_bytes)],
                            keywords=[],
                        ),
                        attr="decode",
                        ctx=ast.Load(),
                    ),
                    args=[],
                    keywords=[],
                )
                return ast.copy_location(new_node, node)
            return node

    try:
        tree = ast.parse(source)
        tree = StringLiteralTransformer().visit(tree)
        ast.fix_missing_locations(tree)
        transformed = ast.unparse(tree)
    except Exception:
        transformed = source

    lines = transformed.splitlines()
    compressed = []
    chunk = []
    indent = ""
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        curr_indent = line[:len(line) - len(line.lstrip())]
        if not any(stripped.startswith(kw) for kw in ("def ", "class ", "if ", "elif ", "else:", "for ", "while ", "try:", "except", "finally:", "with ", "@")):
            if chunk and curr_indent == indent:
                candidate = indent + "; ".join(chunk + [stripped])
                try:
                    ast.parse(candidate)
                    chunk.append(stripped)
                    continue
                except Exception:
                    pass
        if chunk:
            compressed.append(indent + "; ".join(chunk))
            chunk = []
        chunk = [stripped]
        indent = curr_indent

    if chunk:
        compressed.append(indent + "; ".join(chunk))

    result = "\n".join(compressed)
    try:
        ast.parse(result)
        return result
    except Exception:
        return transformed


def apply_custom_flattening(source: str, seed: int = 42) -> str:
    """
    Obfuscation Technique 3: Control-Flow Flattening simulation.
    Wraps execution inside a state-machine dispatcher loop with opaque switch states.
    """
    rng = random.Random(seed)
    lines = [line for line in source.splitlines() if line.strip() and not line.strip().startswith("#")]
    
    # Encode statements as discrete states
    states = []
    for idx, line in enumerate(lines):
        state_key = (idx + 1) * 10
        # encode statement into base64 to simulate serialized block execution
        b64_stmt = base64.b64encode(line.encode()).decode()
        states.append((state_key, b64_stmt))

    # Shuffle state order
    shuffled = list(states)
    rng.shuffle(shuffled)

    header = [
        "# [DISSECT: Custom Control-Flow Flattening Obfuscation]",
        "import base64",
        f"_dispatcher_state = 10",
        f"_state_table = {{"
    ]
    for s_id, s_code in shuffled:
        header.append(f"    {s_id}: b'{s_code}',")
    header.append("}")
    header.append("while _dispatcher_state in _state_table:")
    header.append("    _next_op = base64.b64decode(_state_table[_dispatcher_state]).decode()")
    header.append("    exec(_next_op, globals())")
    header.append("    _dispatcher_state += 10")

    return "\n".join(header)


def apply_pyarmor_simulation(source: str, seed: int = 42) -> str:
    """
    Obfuscation Technique 4: PyArmor-inspired bytecode wrapper simulation.
    Embeds code inside a runtime packer header with dummy bootstrap verification.
    """
    encoded_payload = base64.b64encode(source.encode()).decode()
    header = f'''# -*- coding: utf-8 -*-
# Protected by PyArmor (Simulation Engine v1.0.0)
__pyarmor__(__name__, __file__, b'{encoded_payload[:40]}...')

import base64 as _pyarmor_b64
_pyarmor_runtime_blob = b"""{encoded_payload}"""

def _pyarmor_bootstrap():
    _raw_bytes = _pyarmor_b64.b64decode(_pyarmor_runtime_blob)
    return compile(_raw_bytes.decode('utf-8'), '<dissect_pyarmor_virtual>', 'exec')

exec(_pyarmor_bootstrap(), globals())
'''
    return header
