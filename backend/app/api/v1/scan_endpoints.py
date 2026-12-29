"""
FastAPI Endpoints for Real-Time File Discovery, Scan Scope, Filesystem Monitoring,
SSE Telemetry Stream, and Privacy-Governed LLM Configuration.
"""

import asyncio
import json
import os
import time
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query, BackgroundTasks, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.app.core.scan_scope import scan_scope
from backend.app.core.orchestrator import orchestrator
from backend.app.discovery.file_discovery import FileDiscoveryService
from backend.app.monitoring.fs_monitor import fs_monitor
from backend.app.db.database import db
from backend.app.llm.provider import LLMExplanationService
from backend.app.core.logging_config import get_logger

logger = get_logger("scan_endpoints")

router = APIRouter(prefix="", tags=["File Discovery & Monitoring"])

# Event streaming queue manager
_event_queues: List[asyncio.Queue] = []
_active_scan_task: Optional[asyncio.Task] = None
_scan_running = False


def _event_listener(event_data: Dict[str, Any]):
    """Bridge sync fs_monitor events to async SSE queues."""
    for q in list(_event_queues):
        try:
            q.put_nowait(event_data)
        except Exception:
            pass


# Subscribe listener to fs_monitor
fs_monitor.subscribe_events(_event_listener)


# ==================== Request Schemas ====================

class AddRootRequest(BaseModel):
    path: str


class RemoveRootRequest(BaseModel):
    path: str


class AddExclusionRequest(BaseModel):
    pattern: str


class LLMConfigRequest(BaseModel):
    external_enabled: bool
    provider: str  # "none", "gemini", "ollama", "openai_compatible"


class StartScanRequest(BaseModel):
    deep_inspect_candidates: bool = True


# ==================== Scope & Config Endpoints ====================

@router.get("/scan/config")
async def get_scan_configuration():
    """Returns current scan scope configuration, exclusions, and privacy guarantees."""
    return {
        "status": scan_scope.get_status_summary(),
        "monitor": fs_monitor.get_status(),
        "scan_running": _scan_running,
    }


@router.post("/scan/roots")
async def add_scan_root(req: AddRootRequest):
    """Registers an approved directory root for file discovery and monitoring."""
    success, result = scan_scope.add_approved_root(req.path)
    if not success:
        raise HTTPException(status_code=400, detail=result)

    # Persist in SQLite
    db.save_scan_root(result)
    fs_monitor._broadcast_event({
        "event_type": "root_added",
        "path": result,
        "timestamp": time.time()
    })
    return {
        "status": "success",
        "canonical_path": result,
        "message": f"Successfully approved scan root: {result}",
    }


@router.delete("/scan/roots")
async def remove_scan_root(req: RemoveRootRequest):
    """Removes an approved scan root."""
    removed = scan_scope.remove_approved_root(req.path)
    if not removed:
        raise HTTPException(status_code=404, detail="Path was not in the approved scan roots list.")

    canonical = os.path.realpath(req.path)
    db.remove_scan_root(canonical)
    fs_monitor._broadcast_event({
        "event_type": "root_removed",
        "path": canonical,
        "timestamp": time.time()
    })
    return {
        "status": "success",
        "message": f"Removed scan root: {canonical}",
    }


@router.post("/scan/exclusions")
async def add_custom_exclusion(req: AddExclusionRequest):
    """Adds a custom path or pattern to the exclusion list."""
    scan_scope.add_custom_exclusion(req.pattern)
    db.save_exclusion(req.pattern)
    return {
        "status": "success",
        "pattern": req.pattern,
        "message": f"Added exclusion pattern: {req.pattern}",
    }


@router.delete("/scan/exclusions")
async def remove_custom_exclusion(pattern: str = Query(...)):
    """Removes a custom exclusion pattern."""
    scan_scope.remove_custom_exclusion(pattern)
    db.remove_exclusion(pattern)
    return {
        "status": "success",
        "pattern": pattern,
        "message": f"Removed exclusion pattern: {pattern}",
    }


# ==================== Discovery & Scan Control ====================

@router.post("/scan/start")
async def start_discovery_scan(req: StartScanRequest, background_tasks: BackgroundTasks):
    """
    Initiates Pass 1 (metadata-only discovery) across approved roots,
    followed by candidate inspection for supported Python candidates.
    """
    global _scan_running
    roots = scan_scope.get_approved_roots()
    if not roots:
        raise HTTPException(
            status_code=400,
            detail="No approved scan roots configured. Please approve a workspace or folder first."
        )

    if _scan_running:
        return {"status": "in_progress", "message": "A discovery scan is already active."}

    _scan_running = True
    fs_monitor._broadcast_event({
        "event_type": "scan_started",
        "roots": roots,
        "timestamp": time.time()
    })

    def run_scan_worker():
        global _scan_running
        try:
            logger.info("Executing Pass 1: Metadata-only discovery...")
            discovered = FileDiscoveryService.discover_metadata_only()
            fs_monitor._broadcast_event({
                "event_type": "discovery_pass1_completed",
                "total_files_discovered": len(discovered),
                "candidates_count": len([d for d in discovered if d.get("is_candidate")]),
                "timestamp": time.time(),
            })

            # Pass 2: Candidate inspection
            if req.deep_inspect_candidates:
                logger.info("Executing Pass 2: Candidate inspection...")
                for meta in discovered:
                    if not _scan_running:
                        break
                    if meta.get("is_candidate"):
                        candidate = FileDiscoveryService.inspect_candidate(meta["canonical_path"])
                        fs_monitor._broadcast_event({
                            "event_type": "candidate_inspected",
                            "candidate": candidate,
                            "timestamp": time.time(),
                        })

                        # If candidate is ready and monitoring is active, orchestrate analysis
                        if candidate.get("status") == "ready_for_analysis":
                            orchestrator.queue_discovered_candidate(meta["canonical_path"], candidate)

            fs_monitor._broadcast_event({
                "event_type": "scan_completed",
                "timestamp": time.time()
            })
        except Exception as e:
            logger.error(f"Discovery scan error: {str(e)}")
            fs_monitor._broadcast_event({
                "event_type": "scan_failed",
                "error": str(e),
                "timestamp": time.time()
            })
        finally:
            _scan_running = False

    background_tasks.add_task(run_scan_worker)
    return {
        "status": "started",
        "approved_roots": roots,
        "message": f"Discovery scan started across {len(roots)} approved root(s).",
    }


@router.post("/scan/cancel")
async def cancel_discovery_scan():
    """Cancels any active discovery scan."""
    global _scan_running
    _scan_running = False
    fs_monitor._broadcast_event({
        "event_type": "scan_cancelled",
        "timestamp": time.time()
    })
    return {"status": "cancelled", "message": "Discovery scan cancelled."}


@router.post("/scan/analyze_path")
async def analyze_discovered_path(req: AddRootRequest):
    """Executes static analysis on an approved discovered candidate file."""
    from backend.app.services.pipeline_service import PipelineService
    is_ok, reason = scan_scope.is_path_approved(req.path)
    if not is_ok:
        raise HTTPException(status_code=400, detail=f"Path boundary violation: {reason}")

    candidate = FileDiscoveryService.inspect_candidate(req.path)
    if candidate.get("status") not in ["ready_for_analysis", "unsupported"]:
        raise HTTPException(status_code=400, detail=f"Candidate not eligible: {candidate.get('error') or candidate.get('reason')}")

    try:
        with open(candidate["canonical_path"], "r", encoding="utf-8", errors="replace") as f:
            src = f.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read candidate: {str(e)}")

    res = PipelineService.execute_analysis(
        source_code=src,
        filename=candidate.get("filename"),
        use_structural_prompt=True,
    )
    return {
        "status": "completed",
        "analysis_id": res["analysis_id"],
        "result": res,
    }


@router.get("/scan/discovered")
async def get_discovered_files(limit: int = 100):
    """Returns inventory of discovered files from persistent storage."""
    return db.get_discovered_files(limit=limit)


# ==================== Real-Time Filesystem Monitoring ====================

@router.post("/monitor/start")
async def start_realtime_monitor():
    """Starts watchdog real-time monitoring on approved scan roots."""
    success, msg = fs_monitor.start_monitoring()
    if not success:
        raise HTTPException(status_code=400, detail=msg)
    return {"status": "started", "message": msg, "details": fs_monitor.get_status()}


@router.post("/monitor/stop")
async def stop_realtime_monitor():
    """Halts watchdog real-time monitoring."""
    success, msg = fs_monitor.stop_monitoring()
    if not success:
        raise HTTPException(status_code=400, detail=msg)
    return {"status": "stopped", "message": msg}


@router.get("/monitor/status")
async def get_monitor_status():
    """Returns status of real-time filesystem monitor."""
    return fs_monitor.get_status()


# ==================== Live SSE Telemetry ====================

@router.get("/events")
async def stream_live_events(request: Request):
    """
    Server-Sent Events (SSE) telemetry stream.
    Broadcasts genuine real-time file discovery, monitoring, and analysis events.
    """
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    _event_queues.append(queue)

    async def event_generator():
        try:
            # Send initial connection ping
            init_event = {
                "event_type": "connected",
                "timestamp": time.time(),
                "monitoring_active": fs_monitor.is_running(),
                "roots_count": len(scan_scope.get_approved_roots()),
            }
            yield f"data: {json.dumps(init_event)}\n\n"

            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    # Heartbeat ping
                    yield f": keepalive {time.time()}\n\n"
        finally:
            if queue in _event_queues:
                _event_queues.remove(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


# ==================== LLM Privacy & Config ====================

@router.get("/llm/config")
async def get_llm_configuration():
    """Returns LLM privacy authorization status and provider configuration."""
    api_key_present = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    return {
        "external_enabled": scan_scope.llm_external_enabled,
        "provider": scan_scope.llm_provider,
        "gemini_api_key_configured": api_key_present,
        "ollama_host": os.environ.get("OLLAMA_HOST", "http://localhost:11434"),
        "privacy_policy": (
            "Privacy Guarantee: By default, DISSECT operates strictly in local-only mode. "
            "No source code or metadata is sent externally unless explicitly authorized. "
            "When enabled, automatic secret screening redacts credentials prior to transmission."
        ),
    }


@router.post("/llm/config")
async def update_llm_configuration(req: LLMConfigRequest):
    """Updates user consent and provider choice for AI semantic explanations."""
    scan_scope.llm_external_enabled = req.external_enabled
    scan_scope.llm_provider = req.provider
    logger.info(f"Updated LLM configuration: provider={req.provider}, external_enabled={req.external_enabled}")
    return {
        "status": "updated",
        "external_enabled": scan_scope.llm_external_enabled,
        "provider": scan_scope.llm_provider,
        "message": "LLM privacy settings updated successfully.",
    }


@router.post("/analysis/{analysis_id}/explain")
async def request_llm_explanation(analysis_id: str):
    """Generates or refreshes the evidence-grounded AI explanation for an investigation."""
    inv = db.get_investigation(analysis_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation record not found.")

    res = LLMExplanationService.generate_explanation(
        analysis_id=analysis_id,
        filename=inv.get("filename", "unknown.py"),
        source_code=inv.get("input_code", ""),
        reconstructed_code=inv.get("reconstructed_program", {}).get("source_code", inv.get("input_code", "")),
        obfuscation_info=inv.get("obfuscation_info", {}),
        reconstruction_info=inv.get("reconstruction_info", {}),
        confidence_info=inv.get("confidence_info", {}),
        behavior_info=inv.get("behavior_info", {}),
        ioc_info=inv.get("ioc_info", {}),
        force_request=True,
    )
    return res
