"""
Unit tests for RestrictedAbstractEvaluator, ExpressionReducingTransformer,
FixedPointSimplifier, and Higher-Order Lambda Reduction.
"""

import ast
import pytest
from backend.app.deobfuscation.abstract_evaluator import (
    AbstractValue,
    RestrictedAbstractEvaluator,
)
from backend.app.deobfuscation.expression_reducer import ExpressionReducingTransformer
from backend.app.deobfuscation.structural_reconstructor import (
    StructuralDeobfuscator,
    FixedPointSimplifier,
)
from backend.app.services.pipeline_service import PipelineService


def test_abstract_evaluator_primitives():
    """Tests arithmetic, bitwise XOR, shifts, and string slicing."""
    # 82 ^ 42 == 120 ('x')
    node1 = ast.parse("82 ^ 42", mode="eval").body
    res1 = RestrictedAbstractEvaluator.evaluate(node1)
    assert res1.is_known is True
    assert res1.value == 120

    # chr(82 ^ 42) == 'x'
    node2 = ast.parse("chr(82 ^ 42)", mode="eval").body
    res2 = RestrictedAbstractEvaluator.evaluate(node2)
    assert res2.is_known is True
    assert res2.value == "x"

    # String concat and slice
    node3 = ast.parse("'hello' + ' ' + 'world'[0:5]", mode="eval").body
    res3 = RestrictedAbstractEvaluator.evaluate(node3)
    assert res3.is_known is True
    assert res3.value == "hello world"


def test_generator_comprehension_reduction():
    """Tests static evaluation of generator comprehensions with ''.join(...)."""
    expr_code = "''.join(chr(c ^ 42) for c in [82, 88, 83])"
    node = ast.parse(expr_code, mode="eval").body
    res = RestrictedAbstractEvaluator.evaluate(node)
    assert res.is_known is True
    assert res.value == "xry"


def test_lambda_constant_reduction():
    """Tests evaluating static lambdas with arguments."""
    code1 = "(lambda x: x + 1)(4)"
    node1 = ast.parse(code1, mode="eval").body
    res1 = RestrictedAbstractEvaluator.evaluate(node1)
    assert res1.is_known is True
    assert res1.value == 5

    code2 = "(lambda fn, val: fn(val))(chr, 65)"
    node2 = ast.parse(code2, mode="eval").body
    res2 = RestrictedAbstractEvaluator.evaluate(node2)
    assert res2.is_known is True
    assert res2.value == "A"


def test_exact_user_prompt_case_partial_recovery_xor_generator():
    """
    CRITICAL USER ACCEPTANCE TEST:
    (lambda _, __, ___: _("".join(___(c ^ 42) for c in __)))(
        exec,
        [82, 88, 83, 68, 94, 2, 12, 98, 79, 70, 70, 69, 22, 10, 125, 69, 88, 70, 78, 11, 12, 3],
        chr
    )
    Must:
    1. Statically reduce lambda arguments and generator join.
    2. Compute decoded text 'xrynt(&Hello< World!&)'.
    3. Because 'xrynt(&Hello< World!&)' is non-Python text, DO NOT invent fake code.
    4. Report partial recovery gracefully without crashing or returning the raw unreduced lambda.
    """
    source_code = """(lambda _, __, ___: _("".join(___(c ^ 42) for c in __)))(
    exec,
    [82, 88, 83, 68, 94, 2, 12, 98, 79, 70, 70, 69, 22, 10, 125, 69, 88, 70, 78, 11, 12, 3],
    chr
)
"""

    result = StructuralDeobfuscator.deobfuscate(source_code)
    assert result["success"] is True
    rec_code = result["reconstructed_code"]

    # Invariant: Lambda must be eliminated, payload decoded
    assert "lambda" not in rec_code
    assert "xrynt" in rec_code

    # Check transformations recorded
    assert len(result["transformations"]) >= 1
    t_types = [t["type"] for t in result["transformations"]]
    assert any("higher_order_lambda_dispatch" in t or "call_expression_reduction" in t for t in t_types)


def test_valid_python_xor_generator_complete_unwrapping():
    """
    Tests complete unwrapping when the XOR decoded string is valid Python:
    print("Hello, World!")
    """
    # 112 ^ 42 = 90 ('p')
    # 114 ^ 42 = 88 ('r')
    # 105 ^ 42 = 83 ('i')
    # 110 ^ 42 = 68 ('n')
    # 116 ^ 42 = 94 ('t')
    # 40  ^ 42 = 2  ('(')
    # 34  ^ 42 = 12 ('"')
    # 72  ^ 42 = 98 ('H')
    # 101 ^ 42 = 79 ('e')
    # 108 ^ 42 = 70 ('l')
    # 108 ^ 42 = 70 ('l')
    # 111 ^ 42 = 69 ('o')
    # 44  ^ 42 = 22 (',')
    # 32  ^ 42 = 10 (' ')
    # 87  ^ 42 = 125('W')
    # 111 ^ 42 = 69 ('o')
    # 114 ^ 42 = 88 ('r')
    # 108 ^ 42 = 70 ('l')
    # 100 ^ 42 = 78 ('d')
    # 33  ^ 42 = 11 ('!')
    # 34  ^ 42 = 12 ('"')
    # 41  ^ 42 = 3  (')')
    source_code = """(lambda _, __, ___: _("".join(___(c ^ 42) for c in __)))(
    exec,
    [90, 88, 67, 68, 94, 2, 8, 98, 79, 70, 70, 69, 6, 10, 125, 69, 88, 70, 78, 11, 8, 3],
    chr
)
"""

    result = StructuralDeobfuscator.deobfuscate(source_code)
    assert result["success"] is True
    rec_code = result["reconstructed_code"]

    # Invariant: Must eliminate lambda and exec completely, leaving clean statement
    assert "lambda" not in rec_code
    assert "exec" not in rec_code
    assert 'print("Hello, World!")' in rec_code or "print('Hello, World!')" in rec_code


def test_pipeline_service_with_xor_reduction():
    """Tests that full pipeline compiles the story for XOR generator sample."""
    source_code = """(lambda _, __, ___: _("".join(___(c ^ 42) for c in __)))(
    exec,
    [82, 88, 83, 68, 94, 2, 12, 98, 79, 70, 70, 69, 22, 10, 125, 69, 88, 70, 78, 11, 12, 3],
    chr
)
"""
    result = PipelineService.execute_analysis(source_code=source_code, filename="xor_exec_test.py")
    assert result is not None
    assert "story_info" in result
    story = result["story_info"]

    # Reconstructed code check
    rec_code = result["reconstruction_info"]["reconstructed_code"]
    assert "lambda" not in rec_code
    assert "xrynt" in rec_code

    # Story steps check
    steps = story["recovery_steps"]
    assert len(steps) >= 3
    step_titles = [s["title"].lower() for s in steps]
    assert any("xor" in t or "integer" in t for t in step_titles)
    assert any("character" in t or "join" in t for t in step_titles)
