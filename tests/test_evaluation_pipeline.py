from backend.app.evaluation.metrics import ReconstructionMetrics as Metrics


def test_formatting_is_not_a_raw_match():
    assert not Metrics.raw_exact_match("x=1", "x = 1")
    assert Metrics.normalized_exact_match("x=1", "x = 1")


def test_invalid_reconstruction():
    assert not Metrics.syntax_validity("def broken(")[0]
