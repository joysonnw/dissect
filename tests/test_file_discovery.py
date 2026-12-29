"""
Unit & Integration Tests for Two-Pass Discovery and Python Format Identification.
"""

import os
import tempfile
import pytest
from pathlib import Path

from backend.app.core.scan_scope import scan_scope
from backend.app.discovery.file_discovery import FileDiscoveryService


@pytest.fixture
def temp_workspace():
    with tempfile.TemporaryDirectory() as tmp_dir:
        scan_scope.add_approved_root(tmp_dir)
        yield tmp_dir
        scan_scope.remove_approved_root(tmp_dir)


def test_metadata_only_discovery_does_not_hash_unrelated_files(temp_workspace):
    # Create benign Python file and unrelated non-candidate files (e.g. image, pdf)
    py_file = Path(temp_workspace) / "script.py"
    py_file.write_text("def add(a, b): return a + b\n", encoding="utf-8")

    doc_file = Path(temp_workspace) / "notes.txt"
    doc_file.write_text("Just some notes.", encoding="utf-8")

    bin_file = Path(temp_workspace) / "photo.jpg"
    bin_file.write_bytes(b"\xff\xd8\xff\xe0" + b"\x00" * 100)

    # Pass 1
    discovered = FileDiscoveryService.discover_metadata_only(temp_workspace)
    assert len(discovered) >= 3

    # Verify Pass 1 items contain metadata only and no sha256
    for item in discovered:
        assert "canonical_path" in item
        assert "file_size" in item
        assert "mtime" in item
        assert "extension" in item
        # Pass 1 must NOT compute SHA-256
        assert "sha256" not in item


def test_candidate_inspection_python_source(temp_workspace):
    py_file = Path(temp_workspace) / "obfuscated.py"
    py_file.write_text("import base64\nexec(base64.b64decode('cHJpbnQoJ2hlbGxvJyk='))\n", encoding="utf-8")

    candidate = FileDiscoveryService.inspect_candidate(str(py_file))
    assert candidate["status"] == "ready_for_analysis"
    assert candidate["file_format"] == "python_source"
    assert candidate["syntax_valid"] is True
    assert candidate["obfuscation_hint"] is True
    assert len(candidate["sha256"]) == 64


def test_candidate_inspection_python_bytecode(temp_workspace):
    # Write Python 3.11 bytecode magic number header
    pyc_file = Path(temp_workspace) / "module.pyc"
    pyc_content = b"\xa7\x0d\x0d\x0a" + b"\x00" * 32
    pyc_file.write_bytes(pyc_content)

    candidate = FileDiscoveryService.inspect_candidate(str(pyc_file))
    assert candidate["file_format"] == "python_bytecode"
    assert "Python 3.11" in candidate["format_detail"]
    assert candidate["sha256"] is not None


def test_candidate_inspection_skips_oversized_file(temp_workspace):
    large_file = Path(temp_workspace) / "huge.py"
    # Write 600KB file (limit is 512KB)
    large_file.write_bytes(b"x = 1\n" * 120000)

    candidate = FileDiscoveryService.inspect_candidate(str(large_file))
    assert candidate["status"] == "skipped"
    assert "exceeds configured limit" in candidate["reason"]
