"""
Privacy-First Scan Scope Manager for DISSECT.
Enforces explicit approved directory roots, sensitive system exclusions,
symbolic link breakout prevention, and canonical path boundary validation.
"""

import os
import platform
import stat
from pathlib import Path
from typing import List, Set, Dict, Any, Optional, Tuple


class ScanScopeManager:
    """
    Manages explicit scan roots, sensitive directory exclusions,
    and canonical path security checks.
    """

    DEFAULT_SENSITIVE_PATTERNS = [
        # Credentials and secrets
        ".ssh",
        ".gnupg",
        ".aws",
        ".azure",
        ".kube",
        ".docker",
        ".password-store",
        # Environment and secret files
        ".env",
        ".env.local",
        ".env.production",
        "id_rsa",
        "id_ed25519",
        "credentials.json",
        "service-account.json",
        # Developer caches and dependency directories
        ".git",
        ".svn",
        ".hg",
        "__pycache__",
        ".pytest_cache",
        "node_modules",
        ".venv",
        "venv",
        "env",
        ".tox",
        ".mypy_cache",
    ]

    def __init__(self):
        self._approved_roots: Set[str] = set()
        self._custom_exclusions: Set[str] = set()
        self._system_exclusions: Set[str] = self._detect_system_exclusions()
        self._monitoring_enabled: bool = False
        self._llm_external_enabled: bool = False
        self._llm_provider: str = "none"  # "none", "gemini", "ollama", "openai_compatible"
        self._scan_mode: str = "metadata_then_candidate"  # conservative two-pass

    def _detect_system_exclusions(self) -> Set[str]:
        """Identifies OS-specific sensitive directories that should never be scanned."""
        exclusions = set()
        system = platform.system().lower()

        if system == "windows":
            windir = os.environ.get("WINDIR", r"C:\Windows")
            system_root = os.environ.get("SystemRoot", r"C:\Windows")
            appdata = os.environ.get("APPDATA")
            localappdata = os.environ.get("LOCALAPPDATA")
            userprofile = os.environ.get("USERPROFILE")

            for p in [windir, system_root, r"C:\Windows\System32", r"C:\Windows\SysWOW64"]:
                if p and os.path.exists(p):
                    exclusions.add(os.path.realpath(p))

            if appdata:
                # Browser and credential storage locations
                for sub in [
                    r"Microsoft\Credentials",
                    r"Mozilla\Firefox\Profiles",
                    r"Google\Chrome\User Data",
                ]:
                    target = os.path.join(appdata, sub)
                    if os.path.exists(target):
                        exclusions.add(os.path.realpath(target))

            if localappdata:
                for sub in [
                    r"Microsoft\Credentials",
                    r"Google\Chrome\User Data",
                    r"BraveSoftware",
                ]:
                    target = os.path.join(localappdata, sub)
                    if os.path.exists(target):
                        exclusions.add(os.path.realpath(target))

            if userprofile:
                for sub in [".ssh", ".aws", ".azure", ".kube"]:
                    target = os.path.join(userprofile, sub)
                    if os.path.exists(target):
                        exclusions.add(os.path.realpath(target))
        else:
            # POSIX / Linux / macOS / WSL
            for p in ["/etc", "/sys", "/proc", "/dev", "/boot", "/var/run", "/run"]:
                if os.path.exists(p):
                    exclusions.add(os.path.realpath(p))

            home = str(Path.home())
            for sub in [".ssh", ".gnupg", ".aws", ".azure", ".kube"]:
                target = os.path.join(home, sub)
                if os.path.exists(target):
                    exclusions.add(os.path.realpath(target))

        return exclusions

    def add_approved_root(self, directory_path: str) -> Tuple[bool, str]:
        """
        Registers an explicit user-approved scan root after canonicalization and safety checks.
        Never allows scanning root drives (e.g. C:\\ or /) directly without specific user confirmation.
        """
        try:
            target = Path(directory_path).expanduser().resolve()
        except Exception as e:
            return False, f"Invalid path syntax: {str(e)}"

        if not target.exists():
            return False, f"Directory does not exist: {target}"

        if not target.is_dir():
            return False, f"Path is not a directory: {target}"

        canonical = os.path.realpath(str(target))

        # Check if user is attempting to add root drive directly
        root_dir = os.path.realpath(target.anchor)
        if canonical == root_dir:
            return False, "Scanning entire filesystem root is disallowed under privacy policy. Please select specific project or research folders."

        # Check against system exclusions
        for excluded in self._system_exclusions:
            if canonical == excluded or canonical.startswith(excluded + os.sep):
                return False, f"Target directory is inside protected system location: {excluded}"

        self._approved_roots.add(canonical)
        return True, canonical

    def remove_approved_root(self, directory_path: str) -> bool:
        """Removes a scan root from the approved set."""
        canonical = os.path.realpath(str(Path(directory_path).expanduser().resolve()))
        if canonical in self._approved_roots:
            self._approved_roots.remove(canonical)
            return True
        return False

    def add_custom_exclusion(self, pattern_or_path: str):
        """Adds a user-specified exclusion (exact path or glob/folder name)."""
        self._custom_exclusions.add(pattern_or_path.strip())

    def remove_custom_exclusion(self, pattern_or_path: str) -> bool:
        """Removes a user-specified exclusion."""
        if pattern_or_path in self._custom_exclusions:
            self._custom_exclusions.remove(pattern_or_path)
            return True
        return False

    def get_approved_roots(self) -> List[str]:
        return sorted(list(self._approved_roots))

    def get_custom_exclusions(self) -> List[str]:
        return sorted(list(self._custom_exclusions))

    def get_system_exclusions(self) -> List[str]:
        return sorted(list(self._system_exclusions))

    def is_path_approved(self, candidate_path: str) -> Tuple[bool, str]:
        """
        Validates that candidate_path:
        1. Resolves strictly inside one of the approved roots.
        2. Does not break out via symlinks or junctions.
        3. Is not covered by system or custom exclusions.
        """
        if not self._approved_roots:
            return False, "No scan roots have been configured or approved."

        try:
            p = Path(candidate_path)
            canonical = os.path.realpath(str(p))
        except Exception as e:
            return False, f"Path resolution failed: {str(e)}"

        # Check if canonical path falls within ANY approved root
        matching_root = None
        for root in self._approved_roots:
            # Check prefix with path separator to avoid partial name match
            if canonical == root or canonical.startswith(root + os.sep):
                matching_root = root
                break

        if not matching_root:
            return False, "Path is outside all approved scan boundaries."

        # Check system exclusions
        for sys_ex in self._system_exclusions:
            if canonical == sys_ex or canonical.startswith(sys_ex + os.sep):
                return False, f"Path is within protected system exclusion: {sys_ex}"

        # Check standard sensitive patterns & custom exclusions against path components
        parts = p.parts
        for part in parts:
            if part in self.DEFAULT_SENSITIVE_PATTERNS:
                return False, f"Path component '{part}' matches default sensitive exclusion pattern."
            if part in self._custom_exclusions:
                return False, f"Path component '{part}' matches user custom exclusion."

        for cust_ex in self._custom_exclusions:
            if cust_ex and (cust_ex in candidate_path or cust_ex == canonical):
                return False, f"Path matched custom exclusion '{cust_ex}'."

        # Check if candidate_path is a symlink pointing outside the matching root
        if os.path.islink(candidate_path):
            real_link_target = os.path.realpath(candidate_path)
            if not (real_link_target == matching_root or real_link_target.startswith(matching_root + os.sep)):
                return False, f"Symbolic link points outside approved boundary: {real_link_target}"

        return True, "Approved"

    # Configuration properties
    @property
    def monitoring_enabled(self) -> bool:
        return self._monitoring_enabled

    @monitoring_enabled.setter
    def monitoring_enabled(self, val: bool):
        self._monitoring_enabled = bool(val)

    @property
    def llm_external_enabled(self) -> bool:
        return self._llm_external_enabled

    @llm_external_enabled.setter
    def llm_external_enabled(self, val: bool):
        self._llm_external_enabled = bool(val)

    @property
    def llm_provider(self) -> str:
        return self._llm_provider

    @llm_provider.setter
    def llm_provider(self, val: str):
        self._llm_provider = val

    def get_status_summary(self) -> Dict[str, Any]:
        """Provides status summary for frontend and telemetry."""
        return {
            "approved_roots": self.get_approved_roots(),
            "approved_roots_count": len(self._approved_roots),
            "custom_exclusions": self.get_custom_exclusions(),
            "system_exclusions_count": len(self._system_exclusions),
            "monitoring_enabled": self._monitoring_enabled,
            "llm_external_enabled": self._llm_external_enabled,
            "llm_provider": self._llm_provider,
            "scan_mode": self._scan_mode,
            "privacy_guarantee": "Strict boundaries enforced. No execution, no silent scanning outside approved roots.",
        }


# Global singleton instance
scan_scope = ScanScopeManager()
