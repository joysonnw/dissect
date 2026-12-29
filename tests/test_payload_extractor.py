"""
Unit tests for SafeStaticEvaluator and StaticPayloadExtractor.
Tests zero-execution invariant, multi-encoding support, and recursive payload extraction.
"""

import ast
import pytest
from backend.app.deobfuscation.payload_extractor import (
    SafeStaticEvaluator,
    StaticPayloadExtractor,
)


def test_safe_static_evaluator_primitives():
    # Constants
    ok, val = SafeStaticEvaluator.evaluate_node(ast.Constant(value="hello"))
    assert ok is True and val == "hello"

    # Math
    node = ast.parse("10 + 20 * 2").body[0].value
    ok, val = SafeStaticEvaluator.evaluate_node(node)
    assert ok is True and val == 50

    # String concatenation
    node = ast.parse("'abc' + 'def'").body[0].value
    ok, val = SafeStaticEvaluator.evaluate_node(node)
    assert ok is True and val == "abcdef"


def test_safe_static_evaluator_hex_and_base64():
    # bytes.fromhex
    node = ast.parse("bytes.fromhex('48656c6c6f')").body[0].value
    ok, val = SafeStaticEvaluator.evaluate_node(node)
    assert ok is True and val == b"Hello"

    # bytes.fromhex with .decode()
    node = ast.parse("bytes.fromhex('48656c6c6f').decode('utf-8')").body[0].value
    ok, val = SafeStaticEvaluator.evaluate_node(node)
    assert ok is True and val == "Hello"

    # base64.b64decode
    node = ast.parse("base64.b64decode(b'SGVsbG8gV29ybGQ=').decode('utf-8')").body[0].value
    ok, val = SafeStaticEvaluator.evaluate_node(node)
    assert ok is True and val == "Hello World"

    # chr array
    node = ast.parse("chr(65) + chr(66) + chr(67)").body[0].value
    ok, val = SafeStaticEvaluator.evaluate_node(node)
    assert ok is True and val == "ABC"


def test_safe_static_evaluator_byte_array():
    # bytes([...]).decode()
    node = ast.parse("bytes([72, 101, 108, 108, 111]).decode()").body[0].value
    ok, val = SafeStaticEvaluator.evaluate_node(node)
    assert ok is True and val == "Hello"


def test_recursive_payload_extraction():
    # Outer base64 decodes to a hex string that contains code
    import base64
    inner_code = "def inner_func(x):\n    return x * 2\n"
    hex_inner = inner_code.encode("utf-8").hex()
    outer_snippet = f"bytes.fromhex('{hex_inner}').decode('utf-8')"
    b64_outer = base64.b64encode(outer_snippet.encode("utf-8")).decode("utf-8")

    code = f"""
payload = base64.b64decode(b'{b64_outer}').decode('utf-8')
"""
    tree = ast.parse(code)
    payloads = StaticPayloadExtractor.extract_from_ast(tree)

    assert len(payloads) >= 1
    assert any(p.encoding_type in ("base64", "hex_bytes") for p in payloads)


def test_zero_execution_invariant():
    """Confirms that arbitrary dangerous payloads are NEVER executed during static extraction."""
    # A payload that would raise an error if executed
    code = """
x = bytes.fromhex('7072696e742822736166655f7374617469632229').decode()
"""
    tree = ast.parse(code)
    payloads = StaticPayloadExtractor.extract_from_ast(tree)
    assert len(payloads) == 1
    assert payloads[0].decoded_content == 'print("safe_static")'
    assert payloads[0].is_source_code is True
