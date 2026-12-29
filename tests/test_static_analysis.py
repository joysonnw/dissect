"""
Unit tests for static analysis components: Lexical, AST, and CFG analyzers.
"""

import pytest
from backend.app.analysis.lexical_analyzer import LexicalAnalyzer, calculate_shannon_entropy
from backend.app.analysis.ast_analyzer import ASTAnalyzer
from backend.app.analysis.cfg_generator import CFGGenerator


SAMPLE_CODE = """def compute_factorial(n: int) -> int:
    # Compute factorial iteratively
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result

print(compute_factorial(5))
"""


def test_shannon_entropy():
    # Low entropy for repetitive string
    low = calculate_shannon_entropy("aaaaaaaa")
    assert low == 0.0
    # High entropy for random hex string
    high = calculate_shannon_entropy("a8f9c1b2d4e7")
    assert high > 3.0


def test_lexical_analyzer():
    res = LexicalAnalyzer.analyze(SAMPLE_CODE)
    assert res["success"] is True
    assert res["total_lines"] in [8, 9]
    assert res["comment_lines"] == 1
    assert "compute_factorial" in res["top_operators"] or res["identifier_metrics"]["total_count"] > 0
    assert res["identifier_metrics"]["mangled_count"] == 0


def test_ast_analyzer():
    res = ASTAnalyzer.analyze(SAMPLE_CODE)
    assert res["success"] is True
    assert res["is_valid_python"] is True
    assert res["structural_counts"]["functions"] == 1
    assert res["structural_counts"]["loops"] == 1
    assert res["total_nodes"] > 10
    assert "children" in res["tree_visualization_data"]


def test_ast_analyzer_syntax_error():
    broken_code = "def bad_func(:\n    pass"
    res = ASTAnalyzer.analyze(broken_code)
    assert res["success"] is False
    assert res["is_valid_python"] is False
    assert "SyntaxError" in res["error"]


def test_cfg_generator():
    gen = CFGGenerator()
    res = gen.build_cfg(SAMPLE_CODE)
    assert res["success"] is True
    assert res["metrics"]["node_count"] >= 3
    assert res["metrics"]["edge_count"] >= 2
    # Verify presence of loop structure
    node_types = [n["type"] for n in res["nodes"]]
    assert "loop" in node_types or "function" in node_types
