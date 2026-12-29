"""
Central Analysis Orchestration Service for DISSECT.
Unifies Workflow A (Manual Paste & Upload) and Workflow B (Automatic Discovery & Monitoring).
Features bounded worker concurrency, content-hash deduplication, database persistence,
and real-time event broadcasting.
"""

import concurrent.futures
import threading
import time
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, Callable, Set

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger
from backend.app.core.task_queue import task_queue, StepStatus
from backend.app.services.pipeline_service import PipelineService
from backend.app.db.database import db
from backend.app.monitoring.fs_monitor import fs_monitor

logger = get_logger("orchestrator")


class AnalysisOrchestrator:
    """Orchestrates manual and automatic analysis jobs across shared worker pools."""

    _instance: Optional["AnalysisOrchestrator"] = None

    def __init__(self, max_workers: int = 2):
        self._max_workers = max_workers
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="dissect_worker")
        self._analyzed_hashes: Dict[str, str] = {}  # sha256 -> analysis_id (deduplication)
        self._active_jobs: Dict[str, str] = {}  # canonical_path -> task_id
        self._lock = threading.Lock()

        # Connect candidate callback from fs_monitor
        fs_monitor.set_candidate_callback(self.queue_discovered_candidate)
        logger.info(f"AnalysisOrchestrator initialized with {max_workers} background workers.")

    @classmethod
    def get_instance(cls) -> "AnalysisOrchestrator":
        if cls._instance is None:
            cls._instance = AnalysisOrchestrator()
        return cls._instance

    def queue_discovered_candidate(self, canonical_path: str, candidate_info: Dict[str, Any]):
        """Called automatically when the filesystem monitor identifies a stable candidate."""
        sha256 = candidate_info.get("sha256")
        if not sha256:
            return

        with self._lock:
            # Deduplication: check if already currently analyzing
            if canonical_path in self._active_jobs:
                logger.debug(f"File {canonical_path} is already currently being analyzed. Skipping.")
                return

            # Deduplication: check if identical hash already analyzed
            if sha256 in self._analyzed_hashes:
                existing_aid = self._analyzed_hashes[sha256]
                logger.info(f"File {canonical_path} has identical SHA-256 ({sha256[:8]}...) to prior analysis {existing_aid}. Deduplicated.")
                db.upsert_discovered_file(
                    canonical_path=canonical_path,
                    filename=candidate_info.get("filename", ""),
                    extension=candidate_info.get("extension", ""),
                    file_size=candidate_info.get("file_size", 0),
                    mtime=candidate_info.get("mtime", 0.0),
                    sha256=sha256,
                    file_format=candidate_info.get("file_format"),
                    triage_status="analyzed",
                    analysis_id=existing_aid,
                )
                fs_monitor._broadcast_event({
                    "event_type": "analysis_deduplicated",
                    "path": canonical_path,
                    "analysis_id": existing_aid,
                    "sha256": sha256,
                    "timestamp": time.time(),
                })
                return

            task_id = f"auto_{uuid.uuid4().hex[:10]}"
            self._active_jobs[canonical_path] = task_id

        task_queue.create_analysis_task(task_id)
        fs_monitor._broadcast_event({
            "event_type": "analysis_queued",
            "path": canonical_path,
            "task_id": task_id,
            "filename": candidate_info.get("filename"),
            "timestamp": time.time(),
        })

        # Submit to worker pool
        self._executor.submit(self._run_file_analysis, canonical_path, candidate_info, task_id)

    def _run_file_analysis(self, canonical_path: str, candidate_info: Dict[str, Any], task_id: str):
        try:
            filename = candidate_info.get("filename") or Path(canonical_path).name
            logger.info(f"Starting automatic analysis on '{filename}' [{task_id}]")

            fs_monitor._broadcast_event({
                "event_type": "analysis_started",
                "path": canonical_path,
                "task_id": task_id,
                "timestamp": time.time(),
            })

            # Read source safely
            with open(canonical_path, "r", encoding="utf-8", errors="replace") as f:
                source_code = f.read()

            result = PipelineService.execute_analysis(
                source_code=source_code,
                filename=filename,
                task_id=task_id,
                use_structural_prompt=True,
            )

            aid = result["analysis_id"]
            sha256 = candidate_info.get("sha256") or result.get("source_hash")

            with self._lock:
                if sha256:
                    self._analyzed_hashes[sha256] = aid
                self._active_jobs.pop(canonical_path, None)

            # Persist in SQLite
            db.save_investigation(result, task_id)
            db.upsert_discovered_file(
                canonical_path=canonical_path,
                filename=filename,
                extension=candidate_info.get("extension", ".py"),
                file_size=candidate_info.get("file_size", len(source_code)),
                mtime=candidate_info.get("mtime", time.time()),
                sha256=sha256,
                file_format="python_source",
                triage_status="completed",
                analysis_id=aid,
            )

            fs_monitor._broadcast_event({
                "event_type": "investigation_completed",
                "path": canonical_path,
                "analysis_id": aid,
                "task_id": task_id,
                "confidence_pct": result.get("confidence_info", {}).get("confidence_percentage", 0),
                "classification": result.get("threat_assessment", {}).get("classification", "LIKELY BENIGN"),
                "timestamp": time.time(),
            })

        except Exception as e:
            logger.error(f"Automatic analysis failed for {canonical_path}: {str(e)}")
            with self._lock:
                self._active_jobs.pop(canonical_path, None)
            task_queue.mark_failed(task_id, str(e))
            fs_monitor._broadcast_event({
                "event_type": "analysis_failed",
                "path": canonical_path,
                "task_id": task_id,
                "error": str(e),
                "timestamp": time.time(),
            })


# Global singleton orchestrator
orchestrator = AnalysisOrchestrator.get_instance()
