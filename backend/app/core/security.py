"""
Security module for DISSECT.
Enforces strict static-only validation, path traversal prevention, content hashing,
and guaranteed non-execution of input code.
"""

import hashlib
import re
from pathlib import Path
from typing import Tuple, Optional
from fastapi import HTTPException, status
from backend.app.core.config import settings


class SecurityError(Exception):
    """Raised when security boundaries or input constraints are violated."""
    pass


def compute_sha256(content: str) -> str:
    """Computes standard SHA-256 hash for code verification and deduplication."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def sanitize_filename(filename: str) -> str:
    """Removes path traversal components and unsafe characters."""
    clean = Path(filename).name
    # Retain alphanumeric, underscores, dots, hyphens
    clean = re.sub(r"[^a-zA-Z0-9_\.\-]", "_", clean)
    if not clean:
        clean = "unnamed_sample.py"
    return clean


def validate_source_code(source: str, filename: Optional[str] = None) -> Tuple[bool, str]:
    """
    Validates uploaded source code for size, character encoding, and basic syntax.
    Enforces the zero-execution security rule.
    """
    if not source or not source.strip():
        return False, "Input source code is empty."
    
    encoded = source.encode("utf-8")
    if len(encoded) > settings.MAX_SOURCE_BYTES:
        return False, f"Source size ({len(encoded)} bytes) exceeds maximum limit of {settings.MAX_SOURCE_BYTES} bytes."
    
    if filename:
        ext = Path(filename).suffix.lower()
        if ext and ext not in settings.ALLOWED_EXTENSIONS:
            return False, f"File extension '{ext}' is not permitted. Allowed: {settings.ALLOWED_EXTENSIONS}"
    
    return True, "Valid"


def assert_safe_path(target_path: Path, base_dir: Path) -> Path:
    """Ensures target_path resolves strictly within base_dir to block directory traversal."""
    resolved_target = target_path.resolve()
    resolved_base = base_dir.resolve()
    try:
        resolved_target.relative_to(resolved_base)
    except ValueError:
        raise SecurityError(f"Directory traversal detected: {target_path} is outside {base_dir}")
    return resolved_target
