"""
Unit & Integration Tests for Watchdog Real-Time Filesystem Monitoring.
"""

import os
import tempfile
import time
import pytest
from pathlib import Path

from backend.app.core.scan_scope import scan_scope
from backend.app.monitoring.fs_monitor import fs_monitor


def test_monitor_lifecycle_and_events():
    with tempfile.TemporaryDirectory() as temp_root:
        scan_scope.add_approved_root(temp_root)

        events_received = []

        def event_sink(evt):
            events_received.append(evt)

        fs_monitor.subscribe_events(event_sink)

        try:
            started, msg = fs_monitor.start_monitoring()
            assert started is True
            assert fs_monitor.is_running() is True

            # Create a benign python file in monitored directory
            test_file = Path(temp_root) / "live_sample.py"
            test_file.write_text("print('monitoring test')\n", encoding="utf-8")

            # Wait briefly for watchdog event processing
            time.sleep(1.0)

            # Check that watchdog picked up the file creation/modification event
            event_types = [e.get("event_type") for e in events_received]
            assert any(t in event_types for t in ["file_created", "file_modified", "candidate_ready"])

            # Delete file
            test_file.unlink()
            time.sleep(0.5)

            # Stop monitoring
            stopped, smsg = fs_monitor.stop_monitoring()
            assert stopped is True
            assert fs_monitor.is_running() is False

        finally:
            fs_monitor.unsubscribe_events(event_sink)
            scan_scope.remove_approved_root(temp_root)
