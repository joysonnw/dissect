"""
Unit tests for SemanticInterpreter and 4-question progressive story engine.
Tests:
1. What was hidden extraction (payload counts, encodings, wrappers)
2. How was it recovered (interactive step sequence and 'Why?' evidence)
3. What does it do (plain-English numbered steps & per-function roles)
4. How sure are we (confidence verdict, verified facts vs uncertainties)
5. Section 52 master acceptance test on nested exec lambda sample
"""

import ast
import pytest
from backend.app.services.pipeline_service import PipelineService
from backend.app.semantic.semantic_interpreter import SemanticInterpreter


def test_acceptance_test_section_52_nested_exec_greet():
    """
    Acceptance test from Master Prompt Section 52:
    Input with hex-encoded string inside lambda and exec().
    Must produce:
    - High confidence
    - What was hidden: Function greet inside hex string & exec wrapper
    - How was it recovered: Hex -> Python source -> exec() removed -> Function recovered
    - What does it do: 1. Accepts name, 2. Creates greeting, 3. Prints message
    - Reconstructed code: def greet(name): ... greet("Alice")
    """
    source_code = """_0x4a2c = "Alice"

_0xb1f9 = lambda _0x3e1d: exec(
    bytes.fromhex(
        "646566206772656574286e616d65293a0a202020206d657373616765203d20662257656c636f6d65206261636b2c207b6e616d657d21220a202020207072696e74286d657373616765290a6772656574285f30783365316429"
    ).decode("utf-8")
)

_0xb1f9(_0x4a2c)
"""

    result = PipelineService.execute_analysis(source_code=source_code, filename="test_greet.py")
    assert result is not None
    assert "story_info" in result

    story = result["story_info"]
    rec_code = result["reconstruction_info"]["reconstructed_code"]

    # 1. Reconstructed code verification
    assert "def greet(name):" in rec_code
    assert 'print(message)' in rec_code
    assert "exec(" not in rec_code
    assert "lambda" not in rec_code

    # 2. What was hidden?
    what_hidden = story["what_was_hidden"]
    assert what_hidden["payload_count"] >= 1
    assert any("hex" in enc.lower() for enc in what_hidden["encodings_detected"])
    assert "greet" in what_hidden["summary"].lower() or any("greet" in e.lower() for e in what_hidden["recovered_entities"])

    # 3. How was it recovered?
    recovery_steps = story["recovery_steps"]
    assert len(recovery_steps) >= 4
    step_titles = [s["title"].lower() for s in recovery_steps]
    assert any("hex" in t or "decod" in t for t in step_titles)
    assert any("exec" in t or "wrapper" in t for t in step_titles)
    assert any("function" in t or "reconstruct" in t for t in step_titles)

    # Every step must have 'why' and 'evidence'
    for s in recovery_steps:
        assert len(s["why"]) > 0
        assert len(s["evidence"]) > 0

    # 4. What does it do?
    what_does = story["what_it_does"]
    assert len(what_does["numbered_steps"]) >= 3
    num_text = " ".join(what_does["numbered_steps"]).lower()
    assert "name" in num_text
    assert "message" in num_text or "greet" in num_text
    assert "print" in num_text

    # Function role
    funcs = what_does["functions"]
    assert len(funcs) >= 1
    assert funcs[0]["name"] == "greet"
    assert "name" in [inp["name"] for inp in funcs[0]["inputs"]]

    # 5. How sure are we?
    verdict = story["confidence_verdict"]
    assert verdict["status"] == "HIGH CONFIDENCE"
    assert len(verdict["what_we_know"]) >= 2
    assert any("payload decoded" in k.lower() for k in verdict["what_we_know"])
    assert any("valid" in k.lower() for k in verdict["what_we_know"])
