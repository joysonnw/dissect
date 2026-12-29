from backend.app.semantic.behavior_analyzer import BehaviorAnalyzer
from backend.app.analysis.syntax_normalizer import SyntaxNormalizer


def test_input_capture_indicator():
    result = BehaviorAnalyzer.analyze("keyboard.on_press(callback)")
    assert any("Input Capture" in f["behavior_name"] for f in result["detailed_findings"])


def test_valid_source_unchanged():
    source = "print('hello')"
    assert SyntaxNormalizer.normalize_if_needed(source)[0] == source
