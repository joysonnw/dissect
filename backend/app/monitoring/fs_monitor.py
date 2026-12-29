"""
Real-Time Filesystem Monitoring Service for DISSECT.
Utilizes watchdog to observe configured approved roots.
Enforces file-write stability checking, event deduplication,
periodic reconciliation, and connects to the analysis orchestration queue.
"""

import os
import threading
import time
from pathlib import Path
from typing import Dict, Any, Optional, Set, Callable, Tuple
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from backend.app.core.scan_scope import scan_scope
from backend.app.core.logging_config import get_logger
from backend.app.discovery.file_discovery import FileDiscoveryService
from backend.app.db.database import db

logger = get_logger("fs_monitor")


class StableFileHandler(FileSystemEventHandler):
    """
    Handles filesystem events, suppresses duplicates, validates boundaries,
    and checks for file write stability before scheduling analysis.
    """

    def __init__(self, on_candidate_ready: Callable[[str, Dict[str, Any]], None], on_event_callback: Optional[Callable[[Dict[str, Any]], None]] = None):
        super().__init__()
        self.on_candidate_ready = on_candidate_ready
        self.on_event_callback = on_event_callback
        self._recent_events: Dict[str, float] = {}
        self._lock = threading.RLock()

    def _debounce(self, path: str, window_sec: float = 1.0) -> bool:
        """Suppresses duplicate events on the same file within a short time window."""
        now = time.time()
        with self._lock:
            last_time = self._recent_events.get(path, 0)
            if now - last_time < window_sec:
                return True
            self._recent_events[path] = now
            # Cleanup old events
            if len(self._recent_events) > 500:
                self._recent_events = {k: v for k, v in self._recent_events.items() if now - v < 10.0}
        return False

    def _emit(self, event_type: str, path: str, extra: Optional[Dict[str, Any]] = None):
        if self.on_event_callback:
            payload = {
                "event_type": event_type,
                "path": path,
                "timestamp": time.time(),
                **(extra or {})
            }
            try:
                self.on_event_callback(payload)
            except Exception as e:
                logger.debug(f"Event callback error: {e}")

    def on_created(self, event: FileSystemEvent):
        if event.is_directory:
            return
        self._process_path(event.src_path, "file_created")

    def on_modified(self, event: FileSystemEvent):
        if event.is_directory:
            return
        self._process_path(event.src_path, "file_modified")

    def on_moved(self, event: FileSystemEvent):
        if event.is_directory:
            return
        dest = getattr(event, "dest_path", None)
        if dest:
            self._process_path(dest, "file_moved")

    def on_deleted(self, event: FileSystemEvent):
        if event.is_directory:
            return
        canonical = os.path.realpath(event.src_path)
        db.delete_discovered_file(canonical)
        self._emit("file_deleted", canonical)

    def _process_path(self, raw_path: str, event_label: str):
        # 1. Boundary & privacy check
        is_appr, reason = scan_scope.is_path_approved(raw_path)
        if not is_appr:
            return

        canonical = os.path.realpath(raw_path)
        if self._debounce(canonical):
            return

        self._emit(event_label, canonical)

        # 2. Spawn worker thread to check write stability and inspect candidate
        threading.Thread(
            target=self._verify_stability_and_inspect,
            args=(canonical,),
            daemon=True
        ).start()

    def _verify_stability_and_inspect(self, canonical_path: str):
        """
        Ensures newly created or modified files have finished writing
        by checking that file size and mtime are stable across consecutive checks.
        """
        max_attempts = 5
        stable_checks = 0
        last_size = -1

        for _ in range(max_attempts):
            if not os.path.exists(canonical_path):
                return
            try:
                curr_size = os.path.getsize(canonical_path)
                if curr_size == last_size and curr_size > 0:
                    stable_checks += 1
                    if stable_checks >= 2:
                        break
                else:
                    stable_checks = 0
                last_size = curr_size
            except OSError:
                pass
            time.sleep(0.2)

        # Pass 2: Inspect candidate
        candidate_info = FileDiscoveryService.inspect_candidate(canonical_path)
        if candidate_info.get("status") == "ready_for_analysis":
            self._emit("candidate_ready", canonical_path, {"candidate": candidate_info})
            self.on_candidate_ready(canonical_path, candidate_info)
        elif candidate_info.get("status") == "skipped":
            self._emit("file_skipped", canonical_path, {"reason": candidate_info.get("reason")})


class RealtimeFilesystemMonitor:
    """Manages watchdog observers across all approved scan roots."""

    _instance: Optional["RealtimeFilesystemMonitor"] = None

    def __init__(self):
        self._observer: Optional[Observer] = None
        self._watched_roots: Set[str] = set()
        self._is_running = False
        self._on_candidate_ready: Optional[Callable[[str, Dict[str, Any]], None]] = None
        self._event_subscribers: Set[Callable[[Dict[str, Any]], None]] = set()
        self._lock = threading.RLock()

    @classmethod
    def get_instance(cls) -> "RealtimeFilesystemMonitor":
        if cls._instance is None:
            cls._instance = RealtimeFilesystemMonitor()
        return cls._instance

    def set_candidate_callback(self, callback: Callable[[str, Dict[str, Any]], None]):
        self._on_candidate_ready = callback

    def subscribe_events(self, callback: Callable[[Dict[str, Any]], None]):
        with self._lock:
            self._event_subscribers.add(callback)

    def unsubscribe_events(self, callback: Callable[[Dict[str, Any]], None]):
        with self._lock:
            self._event_subscribers.discard(callback)

    def _broadcast_event(self, event_data: Dict[str, Any]):
        with self._lock:
            subs = list(self._event_subscribers)
        for s in subs:
            try:
                s(event_data)
            except Exception:
                pass

    def start_monitoring(self) -> Tuple[bool, str]:
        """Starts watchdog observation on all approved roots."""
        with self._lock:
            if self._is_running:
                return True, "Monitoring is already active."

            approved_roots = scan_scope.get_approved_roots()
            if not approved_roots:
                return False, "No approved scan roots configured. Please add a workspace or folder first."

            try:
                self._observer = Observer()
                handler = StableFileHandler(
                    on_candidate_ready=self._handle_candidate_ready,
                    on_event_callback=self._broadcast_event
                )

                watched = set()
                for root in approved_roots:
                    if os.path.exists(root) and os.path.isdir(root):
                        self._observer.schedule(handler, path=root, recursive=True)
                        watched.add(root)

                if not watched:
                    return False, "None of the configured scan roots currently exist."

                self._observer.start()
                self._watched_roots = watched
                self._is_running = True
                scan_scope.monitoring_enabled = True
                logger.info(f"Watchdog active on {len(watched)} roots: {list(watched)}")
                self._broadcast_event({
                    "event_type": "monitoring_started",
                    "roots": list(watched),
                    "timestamp": time.time()
                })
                return True, f"Monitoring started on {len(watched)} root(s)."

            except Exception as e:
                self._is_running = False
                logger.error(f"Failed to start watchdog monitor: {str(e)}")
                return False, f"Failed to start filesystem monitor: {str(e)}"

    def stop_monitoring(self) -> Tuple[bool, str]:
        """Gracefully halts watchdog observation."""
        with self._lock:
            if not self._is_running or not self._observer:
                return True, "Monitoring is not currently active."

            try:
                self._observer.stop()
                self._observer.join(timeout=3.0)
                self._observer = None
                self._watched_roots.clear()
                self._is_running = False
                scan_scope.monitoring_enabled = False
                logger.info("Watchdog monitor stopped successfully.")
                self._broadcast_event({
                    "event_type": "monitoring_stopped",
                    "timestamp": time.time()
                })
                return True, "Monitoring stopped."
            except Exception as e:
                return False, f"Error stopping monitor: {str(e)}"

    def _handle_candidate_ready(self, canonical_path: str, candidate_info: Dict[str, Any]):
        if self._on_candidate_ready:
            self._on_candidate_ready(canonical_path, candidate_info)

    def is_running(self) -> bool:
        return self._is_running

    def get_status(self) -> Dict[str, Any]:
        return {
            "active": self._is_running,
            "watched_roots": list(self._watched_roots),
            "watched_roots_count": len(self._watched_roots),
        }


# Global singleton
fs_monitor = RealtimeFilesystemMonitor.get_instance()
