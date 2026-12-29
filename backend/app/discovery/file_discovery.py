"""
Two-Pass File Discovery & Python Format Identification for DISSECT.
Pass 1: Metadata-only discovery (zero content reads for unrelated files).
Pass 2: Candidate inspection (format classification, SHA-256, bounds enforcement).
Strictly read-only; never executes any inspected file.
"""

import ast
import hashlib
import os
import zipfile
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Generator

from backend.app.core.config import settings
from backend.app.core.scan_scope import scan_scope
from backend.app.core.logging_config import get_logger
from backend.app.db.database import db

logger = get_logger("file_discovery")

# Known Python bytecode magic numbers (first 2 or 4 bytes)
PYTHON_BYTECODE_MAGICS = {
    b"\x55\x0d\x0d\x0a": "Python 3.8 bytecode",
    b"\x61\x0d\x0d\x0a": "Python 3.9 bytecode",
    b"\x6f\x0d\x0d\x0a": "Python 3.10 bytecode",
    b"\xa7\x0d\x0d\x0a": "Python 3.11 bytecode",
    b"\xcb\x0d\x0d\x0a": "Python 3.12 bytecode",
    b"\xf3\x0d\x0d\x0a": "Python 3.13 bytecode",
}

SUPPORTED_PYTHON_SOURCE_EXTENSIONS = {".py", ".pyw", ".pyi"}
SUPPORTED_PYTHON_BYTECODE_EXTENSIONS = {".pyc", ".pyo"}
SUPPORTED_ARCHIVE_EXTENSIONS = {".zip", ".whl", ".egg"}


class FileDiscoveryService:
    """Discovers and identifies Python candidates within approved scan boundaries."""

    @classmethod
    def discover_metadata_only(cls, target_root: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Pass 1: Metadata-only discovery.
        Enumerates files inside approved roots. Collects only path, filename, extension,
        size, mtime, and format hints. DOES NOT read file contents or compute hashes.
        """
        roots = [target_root] if target_root else scan_scope.get_approved_roots()
        discovered_metadata = []

        for root in roots:
            is_appr, reason = scan_scope.is_path_approved(root)
            if not is_appr:
                logger.warning(f"Skipping root '{root}': {reason}")
                continue

            try:
                for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                    # Filter directories in-place to prevent entering excluded sensitive locations
                    dirnames[:] = [
                        d for d in dirnames
                        if scan_scope.is_path_approved(os.path.join(dirpath, d))[0]
                    ]

                    for filename in filenames:
                        full_path = os.path.join(dirpath, filename)
                        is_ok, why_not = scan_scope.is_path_approved(full_path)
                        if not is_ok:
                            continue

                        try:
                            # Use stat without reading content
                            stat_res = os.stat(full_path, follow_symlinks=False)
                            # Skip special files / devices / named pipes
                            if not os.path.isfile(full_path):
                                continue

                            ext = Path(filename).suffix.lower()
                            meta = {
                                "canonical_path": os.path.realpath(full_path),
                                "filename": filename,
                                "extension": ext,
                                "file_size": stat_res.st_size,
                                "mtime": stat_res.st_mtime,
                                "format_hint": cls._get_extension_hint(ext),
                                "is_candidate": cls._is_potential_candidate(ext, stat_res.st_size),
                            }
                            discovered_metadata.append(meta)

                            # Persist initial metadata discovery in DB
                            db.upsert_discovered_file(
                                canonical_path=meta["canonical_path"],
                                filename=meta["filename"],
                                extension=meta["extension"],
                                file_size=meta["file_size"],
                                mtime=meta["mtime"],
                                file_format=meta["format_hint"],
                                triage_status="discovered",
                            )

                        except (PermissionError, FileNotFoundError, OSError) as e:
                            logger.debug(f"Could not stat file '{full_path}': {str(e)}")
                            continue

            except Exception as e:
                logger.error(f"Error enumerating root '{root}': {str(e)}")

        return discovered_metadata

    @classmethod
    def inspect_candidate(cls, file_path: str) -> Dict[str, Any]:
        """
        Pass 2: Candidate inspection.
        Only called for potential candidates identified in Pass 1.
        Inspects format, calculates SHA-256, verifies boundaries immediately before reading (TOCTOU protection).
        """
        is_ok, reason = scan_scope.is_path_approved(file_path)
        if not is_ok:
            return {
                "file_path": file_path,
                "status": "rejected",
                "error": f"Security boundary violation: {reason}",
            }

        canonical = os.path.realpath(file_path)
        # Re-verify canonical path before opening
        is_ok_canon, canon_reason = scan_scope.is_path_approved(canonical)
        if not is_ok_canon:
            return {
                "file_path": file_path,
                "status": "rejected",
                "error": f"Boundary violation on canonical path: {canon_reason}",
            }

        try:
            stat_res = os.stat(canonical)
            file_size = stat_res.st_size
            if file_size > settings.MAX_SOURCE_BYTES:
                return {
                    "file_path": canonical,
                    "status": "skipped",
                    "reason": f"File size ({file_size} bytes) exceeds configured limit ({settings.MAX_SOURCE_BYTES} bytes)",
                    "file_size": file_size,
                }

            # Read header bytes first (for format identification)
            header_bytes = b""
            with open(canonical, "rb") as f:
                header_bytes = f.read(1024)

            # Determine format
            format_ident, format_detail = cls._identify_format(canonical, header_bytes)

            # Calculate SHA-256
            sha256_hash = hashlib.sha256()
            with open(canonical, "rb") as f:
                while chunk := f.read(65536):
                    sha256_hash.update(chunk)
            sha256 = sha256_hash.hexdigest()

            # For python source, verify syntax safely
            syntax_valid = None
            syntax_error = None
            is_obfuscated_hint = False

            if format_ident == "python_source":
                try:
                    with open(canonical, "r", encoding="utf-8", errors="replace") as f:
                        src_text = f.read()
                    ast.parse(src_text)
                    syntax_valid = True
                    # Quick lexical hint
                    if any(term in src_text for term in ["b64decode", "base64", "fromhex", "exec(", "eval("]):
                        is_obfuscated_hint = True
                except SyntaxError as se:
                    syntax_valid = False
                    syntax_error = f"Line {se.lineno}: {se.msg}"
                except Exception as e:
                    syntax_valid = False
                    syntax_error = str(e)

            result = {
                "canonical_path": canonical,
                "filename": Path(canonical).name,
                "extension": Path(canonical).suffix.lower(),
                "file_size": file_size,
                "mtime": stat_res.st_mtime,
                "sha256": sha256,
                "file_format": format_ident,
                "format_detail": format_detail,
                "syntax_valid": syntax_valid,
                "syntax_error": syntax_error,
                "obfuscation_hint": is_obfuscated_hint,
                "status": "ready_for_analysis" if format_ident in ["python_source", "python_bytecode"] else "unsupported",
            }

            # Update DB with verified candidate details
            db.upsert_discovered_file(
                canonical_path=canonical,
                filename=result["filename"],
                extension=result["extension"],
                file_size=file_size,
                mtime=stat_res.st_mtime,
                sha256=sha256,
                file_format=format_ident,
                triage_status=result["status"],
                obfuscation_status="suspected" if is_obfuscated_hint else "unknown",
            )

            return result

        except PermissionError:
            return {
                "canonical_path": canonical,
                "status": "permission_denied",
                "error": "Read permission denied by operating system.",
            }
        except Exception as e:
            return {
                "canonical_path": canonical,
                "status": "failed",
                "error": str(e),
            }

    # ==================== Format Identification Helpers ====================

    @classmethod
    def _get_extension_hint(cls, ext: str) -> str:
        if ext in SUPPORTED_PYTHON_SOURCE_EXTENSIONS:
            return "python_source"
        if ext in SUPPORTED_PYTHON_BYTECODE_EXTENSIONS:
            return "python_bytecode"
        if ext in SUPPORTED_ARCHIVE_EXTENSIONS:
            return "python_archive"
        if ext in [".exe", ".dll", ".so", ".bin"]:
            return "binary_executable"
        return "other"

    @classmethod
    def _is_potential_candidate(cls, ext: str, size: int) -> bool:
        if size > settings.MAX_SOURCE_BYTES or size == 0:
            return False
        return (
            ext in SUPPORTED_PYTHON_SOURCE_EXTENSIONS
            or ext in SUPPORTED_PYTHON_BYTECODE_EXTENSIONS
            or ext in SUPPORTED_ARCHIVE_EXTENSIONS
            or ext in [".txt"]
        )

    @classmethod
    def _identify_format(cls, file_path: str, header: bytes) -> Tuple[str, str]:
        ext = Path(file_path).suffix.lower()

        # Check Python bytecode magic
        for magic, label in PYTHON_BYTECODE_MAGICS.items():
            if header.startswith(magic):
                return "python_bytecode", label

        # Check for PyInstaller / PyArmor headers in binaries
        if b"PyInstaller" in header or b"MEI\x0c\x0b\x0a\x0b" in header:
            return "packaged_executable_hint", "Packaged Python Executable (PyInstaller signature)"
        if b"pyarmor" in header.lower() or b"__pyarmor__" in header:
            return "python_source", "PyArmor Protected Source Wrapper"

        # Check zip archive
        if header.startswith(b"PK\x03\x04"):
            try:
                with zipfile.ZipFile(file_path, "r") as z:
                    names = z.namelist()
                    py_files = [n for n in names if n.endswith((".py", ".pyc"))]
                    if py_files:
                        return "python_archive", f"Zip archive containing {len(py_files)} Python artifacts"
                    return "archive", "Zip archive (no Python detected)"
            except Exception:
                return "archive", "Malformed or unreadable archive"

        # Shebang check
        if header.startswith(b"#!") and b"python" in header.split(b"\n")[0].lower():
            return "python_source", "Python Script (shebang detected)"

        # Standard Python extensions
        if ext in SUPPORTED_PYTHON_SOURCE_EXTENSIONS or ext == ".txt":
            # Attempt UTF-8 decode
            try:
                header.decode("utf-8")
                return "python_source", "Python Source File (UTF-8 text)"
            except UnicodeDecodeError:
                return "unsupported", "Non-text file with Python extension"

        return "unsupported", f"Unsupported file type ({ext or 'unknown'})"
