"""
Static Indicator of Compromise (IOC) extractor for Python programs.
Extracts URLs, IP addresses, paths, registry keys, and cryptographic hashes from string literals.
Adheres strictly to the requirement: label items objectively as 'Extracted indicator'
without presuming malicious intent.
"""

import ast
import re
from typing import Dict, Any, List, Set


class IOCExtractor:
    """Statically scans AST string constants for network and file indicators."""

    # Regular expressions for indicator extraction
    URL_REGEX = re.compile(r"https?://(?:[a-zA-Z0-9\-\._~:/?#\[\]@!$&'()*+,;=]+)")
    IPV4_REGEX = re.compile(r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b")
    DOMAIN_REGEX = re.compile(r"\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+(?:com|org|net|edu|gov|io|xyz|info|biz|ru|cn|cc|co)\b", re.IGNORECASE)
    PATH_WIN_REGEX = re.compile(r"(?:[a-zA-Z]:\\(?:[^\\/:*?\"<>|\r\n]+\\)*[^\\/:*?\"<>|\r\n]*)")
    PATH_UNIX_REGEX = re.compile(r"(?:/(?:etc|var|tmp|usr|home|root|bin|opt|dev)/[a-zA-Z0-9_\.\-]+)")
    REGISTRY_REGEX = re.compile(r"(?:HKEY_LOCAL_MACHINE|HKEY_CURRENT_USER|HKLM|HKCU)\\[a-zA-Z0-9_\\-]+", re.IGNORECASE)
    HASH_MD5_REGEX = re.compile(r"\b[a-fA-F0-9]{32}\b")
    HASH_SHA256_REGEX = re.compile(r"\b[a-fA-F0-9]{64}\b")

    @classmethod
    def extract(cls, source_code: str) -> Dict[str, Any]:
        """Extracts indicators from source code strings."""
        indicators: List[Dict[str, Any]] = []
        string_constants: Set[str] = set()

        # Extract string literals from AST
        try:
            tree = ast.parse(source_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if len(node.value.strip()) > 3:
                        string_constants.add(node.value.strip())
        except Exception:
            # Fallback regex search on raw source if unparseable
            for match in re.finditer(r"['\"]([^'\"]{4,})['\"]", source_code):
                string_constants.add(match.group(1))

        for text in string_constants:
            # URLs
            for url in cls.URL_REGEX.findall(text):
                indicators.append({
                    "indicator_type": "URL",
                    "value": url,
                    "label": "Extracted indicator",
                    "context": f"Static string constant containing web URI: {url[:40]}...",
                })

            # IPv4
            for ip in cls.IPV4_REGEX.findall(text):
                # Filter out standard localhost/broadcast defaults
                if ip not in ["127.0.0.1", "0.0.0.0", "255.255.255.255"]:
                    indicators.append({
                        "indicator_type": "IPv4 Address",
                        "value": ip,
                        "label": "Extracted indicator",
                        "context": f"Hardcoded IP network endpoint",
                    })

            # Registry keys
            for reg in cls.REGISTRY_REGEX.findall(text):
                indicators.append({
                    "indicator_type": "Windows Registry Key",
                    "value": reg,
                    "label": "Extracted indicator",
                    "context": "Statically referenced operating system configuration key",
                })

            # Windows / Linux File Paths
            for p in cls.PATH_WIN_REGEX.findall(text):
                if len(p) > 5 and "\\" in p:
                    indicators.append({
                        "indicator_type": "File Path (Windows)",
                        "value": p,
                        "label": "Extracted indicator",
                        "context": "Statically referenced local file path",
                    })
            for p in cls.PATH_UNIX_REGEX.findall(text):
                indicators.append({
                    "indicator_type": "File Path (Unix)",
                    "value": p,
                    "label": "Extracted indicator",
                    "context": "Statically referenced Unix system path",
                })

            # Hashes
            for h in cls.HASH_SHA256_REGEX.findall(text):
                indicators.append({
                    "indicator_type": "SHA-256 Hash",
                    "value": h,
                    "label": "Extracted indicator",
                    "context": "Cryptographic hash digest embedded in string constant",
                })

        # Deduplicate indicators by type and value
        unique_indicators = []
        seen = set()
        for item in indicators:
            key = (item["indicator_type"], item["value"])
            if key not in seen:
                seen.add(key)
                unique_indicators.append(item)

        return {
            "total_indicators": len(unique_indicators),
            "indicators": unique_indicators,
            "disclaimer": "DISSECT extracts static indicators for forensic context. Indicator extraction does not designate an address or file as malicious.",
        }
