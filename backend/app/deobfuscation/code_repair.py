"""
Controlled code repair and syntax validation module for model-generated candidate code.
Verifies syntax via AST, repairs unclosed blocks, cleans hallucinated delimiters,
fixes common indentation errors, and limits iterations to prevent infinite loops.
"""

import ast
import re
from typing import Tuple, List, Dict, Any


class CodeRepairEngine:
    """Attempts controlled deterministic repair on model-generated candidate code."""

    MAX_REPAIR_CYCLES = 3

    @classmethod
    def validate_and_repair(cls, candidate_code: str, max_cycles: int = MAX_REPAIR_CYCLES) -> Dict[str, Any]:
        """
        Validates syntax using ast.parse. If invalid, applies heuristic repair passes
        up to max_cycles.
        """
        cleaned_code = cls._strip_model_artifacts(candidate_code)
        
        # Check initial syntax
        is_valid, err_msg = cls._check_syntax(cleaned_code)
        if is_valid:
            return {
                "success": True,
                "repaired": False,
                "repair_cycles": 0,
                "repaired_code": cleaned_code,
                "original_candidate": candidate_code,
                "validation_error": None,
            }

        current_code = cleaned_code
        cycles_applied = 0

        for cycle in range(1, max_cycles + 1):
            cycles_applied = cycle
            # Strategy 1: Indentation / block closure repair
            current_code = cls._repair_unclosed_blocks(current_code)
            is_valid, err_msg = cls._check_syntax(current_code)
            if is_valid:
                break

            # Strategy 2: Bracket balancing and quote closing
            current_code = cls._balance_delimiters(current_code)
            is_valid, err_msg = cls._check_syntax(current_code)
            if is_valid:
                break

            # Strategy 3: Remove trailing truncated incomplete statement
            current_code = cls._trim_trailing_incomplete_statement(current_code)
            is_valid, err_msg = cls._check_syntax(current_code)
            if is_valid:
                break

        return {
            "success": is_valid,
            "repaired": is_valid and (current_code != cleaned_code),
            "repair_cycles": cycles_applied,
            "repaired_code": current_code if is_valid else cleaned_code,
            "original_candidate": candidate_code,
            "validation_error": None if is_valid else err_msg,
        }

    @staticmethod
    def _check_syntax(code: str) -> Tuple[bool, str]:
        try:
            ast.parse(code)
            return True, "Valid"
        except SyntaxError as e:
            return False, f"SyntaxError line {e.lineno}, col {e.offset}: {e.msg}"

    @staticmethod
    def _strip_model_artifacts(code: str) -> str:
        """Strips markdown code fences, special tokens (<clean>, <meta>, etc.)."""
        c = code.strip()
        # Remove ```python ... ``` fences if present
        c = re.sub(r"^```python\s*", "", c, flags=re.IGNORECASE)
        c = re.sub(r"^```\s*", "", c)
        c = re.sub(r"\s*```$", "", c)
        # Remove tags
        c = re.sub(r"<\/?(deobfuscate|clean|meta)>", "", c)
        return c.strip()

    @staticmethod
    def _repair_unclosed_blocks(code: str) -> str:
        """Ensures that function/loop/if headers ending with ':' have an indented body."""
        lines = code.splitlines()
        repaired_lines = []
        for i, line in enumerate(lines):
            repaired_lines.append(line)
            stripped = line.strip()
            if stripped.endswith(":") and not stripped.startswith("#"):
                # Check if next line has greater indentation
                if i + 1 < len(lines):
                    next_line = lines[i + 1]
                    if next_line.strip() and len(next_line) - len(next_line.lstrip()) <= len(line) - len(line.lstrip()):
                        indent = " " * (len(line) - len(line.lstrip()) + 4)
                        repaired_lines.append(f"{indent}pass")
                else:
                    # Last line ends in ':'
                    indent = " " * (len(line) - len(line.lstrip()) + 4)
                    repaired_lines.append(f"{indent}pass")
        return "\n".join(repaired_lines)

    @staticmethod
    def _balance_delimiters(code: str) -> str:
        """Balances unclosed brackets or strings."""
        # Simple bracket counter
        counts = {"(": 0, "[": 0, "{": 0}
        for char in code:
            if char in "([{":
                counts[char] += 1
            elif char == ")" and counts["("] > 0:
                counts["("] -= 1
            elif char == "]" and counts["["] > 0:
                counts["["] -= 1
            elif char == "}" and counts["{"] > 0:
                counts["{"] -= 1

        closure = ""
        closure += ")" * counts["("]
        closure += "]" * counts["["]
        closure += "}" * counts["{"]
        return code + closure

    @staticmethod
    def _trim_trailing_incomplete_statement(code: str) -> str:
        """Removes the final line if it was cut off during generation."""
        lines = code.splitlines()
        if len(lines) > 2:
            return "\n".join(lines[:-1])
        return code
