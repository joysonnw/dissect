"""
Lightweight asynchronous in-memory task queue and progress tracker.
Tracks step-by-step progress across the 11-step analysis pipeline and ML experiment runs.
"""

import asyncio
import time
import uuid
from typing import Dict, Any, Optional, Callable, List
from enum import Enum
from pydantic import BaseModel


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PipelineStep(BaseModel):
    step_id: int
    name: str
    status: StepStatus = StepStatus.PENDING
    detail: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


STANDARD_PIPELINE_STEPS = [
    (1, "Input Validation"),
    (2, "Lexical Parsing"),
    (3, "AST Extraction"),
    (4, "CFG Extraction"),
    (5, "Obfuscation Detection"),
    (6, "Feature Extraction"),
    (7, "Model Inference"),
    (8, "Structural Validation"),
    (9, "Semantic Reconstruction"),
    (10, "Confidence Estimation"),
    (11, "Report Generation"),
]


class TaskRecord(BaseModel):
    task_id: str
    task_type: str  # 'analysis', 'training', 'dataset_generation', 'evaluation'
    status: StepStatus = StepStatus.PENDING
    created_at: float
    updated_at: float
    current_step: int = 0
    total_steps: int = 11
    steps: List[PipelineStep] = []
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class TaskQueue:
    def __init__(self):
        self._tasks: Dict[str, TaskRecord] = {}
        self._lock = asyncio.Lock()

    def create_analysis_task(self, task_id: Optional[str] = None) -> TaskRecord:
        tid = task_id or f"task_{uuid.uuid4().hex[:12]}"
        now = time.time()
        steps = [
            PipelineStep(step_id=sid, name=name, status=StepStatus.PENDING)
            for sid, name in STANDARD_PIPELINE_STEPS
        ]
        record = TaskRecord(
            task_id=tid,
            task_type="analysis",
            status=StepStatus.PENDING,
            created_at=now,
            updated_at=now,
            current_step=0,
            total_steps=len(steps),
            steps=steps,
        )
        self._tasks[tid] = record
        return record

    def get_task(self, task_id: str) -> Optional[TaskRecord]:
        return self._tasks.get(task_id)

    def update_step(
        self,
        task_id: str,
        step_id: int,
        status: StepStatus,
        detail: Optional[str] = None,
        result_payload: Optional[Dict[str, Any]] = None
    ):
        record = self._tasks.get(task_id)
        if not record:
            return
        record.updated_at = time.time()
        record.status = StepStatus.RUNNING
        for s in record.steps:
            if s.step_id == step_id:
                s.status = status
                if detail:
                    s.detail = detail
                if status == StepStatus.RUNNING and not s.started_at:
                    s.started_at = time.time()
                    record.current_step = step_id
                elif status in [StepStatus.COMPLETED, StepStatus.FAILED]:
                    s.completed_at = time.time()
                break
        
        if result_payload:
            if record.result is None:
                record.result = {}
            record.result.update(result_payload)

    def mark_completed(self, task_id: str, result: Dict[str, Any]):
        record = self._tasks.get(task_id)
        if record:
            record.status = StepStatus.COMPLETED
            record.updated_at = time.time()
            record.result = result

    def mark_failed(self, task_id: str, error: str):
        record = self._tasks.get(task_id)
        if record:
            record.status = StepStatus.FAILED
            record.updated_at = time.time()
            record.error = error


task_queue = TaskQueue()
