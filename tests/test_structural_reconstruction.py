"""
Unit tests for StructuralDeobfuscator and 4-tier deobfuscation assessment.
Tests dynamic wrapper elimination (lambda exec, standalone exec), secondary AST merging,
identifier normalization, and multi-tier reporting.
"""

import ast
import pytest
from backend.app.deobfuscation.structural_reconstructor import StructuralDeobfuscator
from backend.app.confidence.confidence_engine import ConfidenceEngine


def test_lambda_exec_structural_unwrapping():
    """Tests unwrapping of lambda _0xb1f9: exec(bytes.fromhex(...)) into explicit function definition."""
    obfuscated_code = """_0x4a2c = "Alice"
_0xb1f9 = lambda _0x3e1d: exec(
    bytes.fromhex("646566206772656574286e616d65293a0a202020206d657373616765203d20662257656c636f6d65206261636b2c207b6e616d657d21220a202020207072696e74286d657373616765290a6772656574285f30783365316429").decode("utf-8")
)
_0xb1f9(_0x4a2c)
"""
    result = StructuralDeobfuscator.deobfuscate(obfuscated_code)
    assert result["success"] is True
    rec_code = result["reconstructed_code"]

    # Invariant checks:
    # 1. exec() and lambda must be eliminated
    assert "exec(" not in rec_code
    assert "lambda" not in rec_code

    # 2. Reconstructed function def must exist
    assert "def greet(name):" in rec_code
    assert "greet(name)" in rec_code

    # 3. Must be valid Python syntax
    tree = ast.parse(rec_code)
    assert len(tree.body) >= 2

    # 4. Check 4-tier report
    tiers = result["tier_reports"]
    assert tiers["tier1_encoding_recovery"]["embedded_source_recovered"] is True
    assert tiers["tier3_structural_reconstruction"]["dynamic_wrappers_removed_count"] >= 1
    assert "greet" in tiers["tier4_semantic_reconstruction"]["recovered_functions"]


def test_standalone_exec_statement_inlining():
    """Tests unwrapping of standalone exec(b64decode(...)) statement."""
    obfuscated_code = """import base64
exec(base64.b64decode(b'ZGVmIGNvbXB1dGVfc3VtKGEsIGIpOgogICAgcmV0dXJuIGEgKyBiCnByaW50KGNvbXB1dGVfc3VtKDMsIDcpKQ==').decode())
"""
    result = StructuralDeobfuscator.deobfuscate(obfuscated_code)
    assert result["success"] is True
    rec_code = result["reconstructed_code"]

    # exec wrapper eliminated and inner function inlined
    assert "exec(" not in rec_code
    assert "def compute_sum" in rec_code
    assert "compute_sum(3, 7)" in rec_code


def test_opaque_predicate_and_dead_branch_elimination():
    """Tests elimination of 'if False:' dead code branches."""
    code = """if False:
    'opaque_predicate_bogus_branch'

def add(a, b):
    return a + b
"""
    result = StructuralDeobfuscator.deobfuscate(code)
    assert result["success"] is True
    rec_code = result["reconstructed_code"]
    assert "opaque_predicate_bogus_branch" not in rec_code
    assert "def add" in rec_code


def test_confidence_engine_4_tier_assessment():
    """Tests that ConfidenceEngine produces transparent 4-tier metrics."""
    obf = '_0x1 = lambda y: exec("def f(x): return x")'
    rec = 'def f(x):\n    return x\n'

    conf = ConfidenceEngine.calculate(
        obfuscated_code=obf,
        reconstructed_code=rec,
        tier_reports={
            "tier1_encoding_recovery": {"payloads_extracted_count": 1, "embedded_source_recovered": True},
            "tier2_syntactic_deobfuscation": {"constants_folded_count": 0, "dead_branches_removed_count": 0},
            "tier3_structural_reconstruction": {"dynamic_wrappers_removed_count": 1, "secondary_asts_merged_count": 1},
            "tier4_semantic_reconstruction": {"recovered_functions": ["f"], "normalized_identifiers_count": 1},
        }
    )

    assert "deobfuscation_tiers" in conf
    tiers = conf["deobfuscation_tiers"]
    assert "tier1_encoding_recovery" in tiers
    assert "tier2_syntactic_deobfuscation" in tiers
    assert "tier3_structural_reconstruction" in tiers
    assert "tier4_semantic_reconstruction" in tiers
    assert conf["confidence_percentage"] >= 70
