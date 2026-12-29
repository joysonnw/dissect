"""
Pydantic data schemas for DISSECT API request and response contracts.
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    source_code: str = Field(..., description="Python source code to inspect and deobfuscate")
    filename: Optional[str] = Field(None, description="Optional filename for metadata")
    reference_code: Optional[str] = Field(None, description="Ground truth clean source if available")
    use_structural_prompt: bool = Field(True, description="Enable structure-aware AST/CFG prompt conditioning")
    temperature: float = Field(0.0, description="Sampling temperature (0.0 for deterministic evaluation)")
    num_beams: int = Field(3, description="Beam search width")


class PipelineStepResponse(BaseModel):
    step_id: int
    name: str
    status: str
    detail: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


class AnalysisResult(BaseModel):
    analysis_id: str
    created_at: float
    filename: Optional[str] = None
    evaluation_mode: str
    source_hash: str
    lexical_info: Dict[str, Any]
    ast_info: Dict[str, Any]
    cfg_info: Dict[str, Any]
    obfuscation_info: Dict[str, Any]
    reconstruction_info: Dict[str, Any]
    behavior_info: Dict[str, Any]
    ioc_info: Dict[str, Any]
    confidence_info: Dict[str, Any]
    explanation_info: Dict[str, Any]
    story_info: Optional[Dict[str, Any]] = None
    threat_assessment: Optional[Dict[str, Any]] = None


class AnalyzeResponse(BaseModel):
    task_id: str
    analysis_id: str
    status: str
    result: Optional[AnalysisResult] = None
    steps: List[PipelineStepResponse] = []


class DatasetGenRequest(BaseModel):
    seed: int = 42
    force_regenerate: bool = False


class DatasetStatsResponse(BaseModel):
    total_base_programs: int
    total_samples: int
    syntax_validity_rate_pct: float
    split_counts: Dict[str, int]
    zero_leakage_verified: bool
    manifest_file: str


class TrainingStartRequest(BaseModel):
    epochs: int = 3
    batch_size: int = 4
    learning_rate: float = 5e-5
    max_samples: int = 40


class AblationRunRequest(BaseModel):
    max_test_samples: int = 15
