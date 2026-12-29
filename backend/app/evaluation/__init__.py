"""
DISSECT Evaluation Module
Provides metric calculation, behavioral equivalence sandbox testing, ablation runners,
and the comprehensive EvaluationEngine pipeline.
"""

from backend.app.evaluation.metrics import ReconstructionMetrics
from backend.app.evaluation.behavioral_harness import BehavioralEquivalenceHarness
from backend.app.evaluation.ablation_runner import AblationRunner

__all__ = [
    "ReconstructionMetrics",
    "BehavioralEquivalenceHarness",
    "AblationRunner",
    "EvaluationEngine",
]

def __getattr__(name):
    if name == "EvaluationEngine":
        from backend.app.evaluation.pipeline import EvaluationEngine
        return EvaluationEngine
    raise AttributeError(name)
