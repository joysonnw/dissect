"""
Unit tests for obfuscation detection and transformation methods.
Verifies that OBFUSCATION != MALWARE distinction is maintained and patterns are identified.
"""

import pytest
from backend.app.analysis.lexical_analyzer import LexicalAnalyzer
from backend.app.analysis.ast_analyzer import ASTAnalyzer
from backend.app.analysis.obfuscation_detector import ObfuscationDetector
from backend.app.dataset.obfuscators import apply_ast_obfuscation, apply_tokenize_obfuscation


CLEAN_CODE = """def add_numbers(a: int, b: int) -> int:
    return a + b
"""

OBFUSCATED_CODE = """import base64
_0x1a2b = 10
_0x3c4d = 20
_0xdead = False
if _0xdead:
    pass
def _0x5e6f(_0x7a8b):
    return __import__('base64').b64decode(b'VGVzdFBheWxvYWQ=').decode()
"""


def test_clean_code_obfuscation_score():
    ast_info = ASTAnalyzer.analyze(CLEAN_CODE)
    lex_info = LexicalAnalyzer.analyze(CLEAN_CODE)
    res = ObfuscationDetector.detect(CLEAN_CODE, ast_info, lex_info)
    assert res["is_obfuscated"] is False
    assert res["overall_obfuscation_score"] < 0.35
    assert "Obfuscation detection does NOT imply malicious software intent" in res["safety_note"]


def test_obfuscated_code_detection():
    ast_info = ASTAnalyzer.analyze(OBFUSCATED_CODE)
    lex_info = LexicalAnalyzer.analyze(OBFUSCATED_CODE)
    res = ObfuscationDetector.detect(OBFUSCATED_CODE, ast_info, lex_info)
    assert res["is_obfuscated"] is True
    assert res["overall_obfuscation_score"] >= 0.35
    patterns = [p["pattern"] for p in res["detailed_findings"]]
    assert any("Identifier Mangling" in p for p in patterns) or any("String Encoding" in p for p in patterns)


def test_ast_obfuscator_transformation():
    obf = apply_ast_obfuscation(CLEAN_CODE, seed=42)
    assert "_0x" in obf
    assert "opaque_predicate" in obf or "False" in obf


def test_tokenize_obfuscator_transformation():
    code_with_str = "message = 'SensitiveConfigurationString'"
    obf = apply_tokenize_obfuscation(code_with_str, seed=42)
    assert "b64decode" in obf
