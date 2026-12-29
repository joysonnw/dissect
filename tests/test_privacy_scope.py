"""
Unit & Integration Tests for Privacy Boundaries, Scan Scope Enforcement, and Sensitive Exclusions.
"""

import os
import tempfile
import pytest
from pathlib import Path

from backend.app.core.scan_scope import ScanScopeManager
from backend.app.llm.provider import SecretScreener, LLMExplanationService


def test_scan_scope_blocks_unapproved_paths():
    manager = ScanScopeManager()
    with tempfile.TemporaryDirectory() as approved_dir, tempfile.TemporaryDirectory() as unapproved_dir:
        manager.add_approved_root(approved_dir)

        # File inside approved root
        inside_file = os.path.join(approved_dir, "test_script.py")
        Path(inside_file).write_text("print('hello')", encoding="utf-8")
        is_ok, reason = manager.is_path_approved(inside_file)
        assert is_ok is True
        assert reason == "Approved"

        # File outside approved root
        outside_file = os.path.join(unapproved_dir, "outside_script.py")
        Path(outside_file).write_text("print('outside')", encoding="utf-8")
        is_ok, reason = manager.is_path_approved(outside_file)
        assert is_ok is False
        assert "outside all approved scan boundaries" in reason


def test_scan_scope_rejects_root_drive():
    manager = ScanScopeManager()
    root_drive = Path.cwd().anchor  # e.g. "C:\\" or "/"
    is_added, msg = manager.add_approved_root(root_drive)
    assert is_added is False
    assert "disallowed under privacy policy" in msg


def test_scan_scope_blocks_sensitive_patterns():
    manager = ScanScopeManager()
    with tempfile.TemporaryDirectory() as approved_dir:
        manager.add_approved_root(approved_dir)

        # .ssh subdirectory
        ssh_dir = os.path.join(approved_dir, ".ssh")
        os.makedirs(ssh_dir, exist_ok=True)
        key_file = os.path.join(ssh_dir, "id_rsa")
        Path(key_file).write_text("fake_key", encoding="utf-8")
        is_ok, reason = manager.is_path_approved(key_file)
        assert is_ok is False
        assert "sensitive exclusion pattern" in reason

        # .env file
        env_file = os.path.join(approved_dir, ".env")
        Path(env_file).write_text("SECRET=12345", encoding="utf-8")
        is_ok, reason = manager.is_path_approved(env_file)
        assert is_ok is False

        # __pycache__ directory
        cache_dir = os.path.join(approved_dir, "__pycache__")
        os.makedirs(cache_dir, exist_ok=True)
        cache_file = os.path.join(cache_dir, "foo.cpython-313.pyc")
        Path(cache_file).write_bytes(b"dummy")
        is_ok, reason = manager.is_path_approved(cache_file)
        assert is_ok is False


def test_scan_scope_path_traversal_prevention():
    manager = ScanScopeManager()
    with tempfile.TemporaryDirectory() as approved_dir:
        manager.add_approved_root(approved_dir)
        traversal_path = os.path.join(approved_dir, "..", "..", "Windows", "System32", "cmd.exe")
        is_ok, reason = manager.is_path_approved(traversal_path)
        assert is_ok is False


def test_secret_screening_and_redaction():
    sample_text = (
        "import requests\n"
        "api_key = 'AIzaSyD-1234567890abcdefghijklmnopqr'\n"
        "password = 'super_secret_password_123'\n"
        "headers = {'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.token'}\n"
    )
    redacted, detected = SecretScreener.screen_and_redact(sample_text)
    assert len(detected) >= 2
    assert "AIzaSyD-1234567890abcdefghijklmnopqr" not in redacted
    assert "super_secret_password_123" not in redacted
    assert "[REDACTED" in redacted


def test_local_only_llm_mode_default():
    manager = ScanScopeManager()
    assert manager.llm_external_enabled is False

    # Call LLMExplanationService with external LLM disabled
    res = LLMExplanationService.generate_explanation(
        analysis_id="test_aid",
        filename="test.py",
        source_code="x = 1",
        reconstructed_code="x = 1",
        obfuscation_info={"detected_patterns": []},
        reconstruction_info={"engine": "static"},
        confidence_info={"confidence_percentage": 90},
        behavior_info={"neutral_behavior_categories": []},
        ioc_info={},
    )
    assert res["status"] == "disabled"
    assert "Privacy-First" in res["message"]
    assert "Deterministic static analysis" in res["summary"]
