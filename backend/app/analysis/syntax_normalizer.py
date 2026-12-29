"""
Syntax Normalization Module for DISSECT.
Deterministically normalizes legacy Python 2 idioms (or mixed syntax) to Python 3 valid syntax
so static AST parsers and analyzers can safely inspect legacy and vxunderground malware
without failing with SyntaxErrors.
"""

import ast
import re
from typing import Tuple, Optional


class SyntaxNormalizer:
    """Normalizes legacy Python syntax to valid Python 3 AST-parseable source."""

    @classmethod
    def normalize_if_needed(cls, source_code: str) -> Tuple[str, bool, Optional[str]]:
        """
        Tests if source_code parses cleanly with ast.parse.
        If it fails with a SyntaxError, attempts safe normalization of common legacy patterns:
        - print statements without parentheses (print "...") -> print(...)
        - multiline print statements (print \"\"\"...\"\"\") -> print(\"\"\"...\"\"\")
        - print with file redirection: print >>sys.stderr, "..." -> print("...", file=sys.stderr)
        - except statements: except Exception, e: -> except Exception as e:
        - exec statements: exec code in globals, locals -> exec(code, globals, locals)
        - exec code -> exec(code)
        - legacy octal numbers (0777 -> 0o777)
        - raw_input(...) -> input(...)

        Returns:
            (transformed_code, was_normalized, error_message)
            If already valid Python 3: returns (source_code, False, None)
            If normalization succeeds: returns (normalized_code, True, None)
            If normalization fails: returns (source_code, False, error_message)
        """
        if not source_code or not source_code.strip():
            return source_code, False, None

        try:
            ast.parse(source_code)
            return source_code, False, None
        except SyntaxError as orig_err:
            first_err = f"SyntaxError at line {orig_err.lineno}, col {orig_err.offset}: {orig_err.msg}"

        # Attempt legacy syntax transformation
        normalized = cls._transform_legacy_syntax(source_code)
        try:
            ast.parse(normalized)
            return normalized, True, None
        except SyntaxError as second_err:
            # If transformation didn't fully resolve syntax, return original source and error
            return source_code, False, first_err

    @classmethod
    def _transform_legacy_syntax(cls, source_code: str) -> str:
        """Applies deterministic regex transformations to upgrade legacy Python 2 constructs."""
        lines = source_code.splitlines(keepends=True)
        new_lines = []
        in_triple_quote: Optional[str] = None

        for line in lines:
            stripped = line.strip()

            # If we are inside an unclosed multiline print statement:
            if in_triple_quote:
                if in_triple_quote in line:
                    idx = line.find(in_triple_quote) + len(in_triple_quote)
                    line = line[:idx] + ")" + line[idx:]
                    in_triple_quote = None
                new_lines.append(line)
                continue

            # 1. Transform: except Exception, e: -> except Exception as e:
            line = re.sub(
                r"^(\s*except\s+[\w\.\(\)\,\s]+?)\s*,\s*([a-zA-Z_]\w*)\s*:",
                r"\1 as \2:",
                line
            )

            # 2. Transform: print >>stream, ... -> print(..., file=stream)
            redir_match = re.match(r"^(\s*)print\s*>>\s*([a-zA-Z0-9_\.]+)\s*,\s*(.*)$", line)
            if redir_match:
                indent = redir_match.group(1)
                stream = redir_match.group(2)
                content = redir_match.group(3).rstrip("\r\n")
                if content:
                    line = f"{indent}print({content}, file={stream})\n"
                else:
                    line = f"{indent}print(file={stream})\n"
            else:
                # 3. Check for multiline print: print """... or print '''...
                triple_match = re.match(r'^(\s*)print\s+("""|\'\'\')(.*)$', line)
                if triple_match:
                    indent = triple_match.group(1)
                    q = triple_match.group(2)
                    rest = triple_match.group(3)
                    if q in rest:
                        idx = rest.find(q) + len(q)
                        line = f"{indent}print({q}{rest[:idx]}){rest[idx:]}"
                    else:
                        in_triple_quote = q
                        line = f"{indent}print({q}{rest}"
                else:
                    # Standard single-line print without parentheses
                    print_match = re.match(r"^(\s*)print\s+([^\(\s].*)$", line)
                    if print_match:
                        indent = print_match.group(1)
                        expr = print_match.group(2).rstrip("\r\n")
                        if expr.endswith(","):
                            line = f"{indent}print({expr[:-1].strip()}, end=' ')\n"
                        else:
                            line = f"{indent}print({expr})\n"
                    elif stripped == "print":
                        indent = line[:len(line) - len(line.lstrip())]
                        line = f"{indent}print()\n"

            # 4. Transform: exec statement
            exec_in_match = re.match(r"^(\s*)exec\s+([^,]+)\s+in\s+([^,]+)\s*,\s*(.*)$", line)
            if exec_in_match:
                indent, code, g, l = exec_in_match.groups()
                line = f"{indent}exec({code.strip()}, {g.strip()}, {l.strip()})\n"
            else:
                exec_in_match2 = re.match(r"^(\s*)exec\s+([^,]+)\s+in\s+(.*)$", line)
                if exec_in_match2:
                    indent, code, g = exec_in_match2.groups()
                    line = f"{indent}exec({code.strip()}, {g.strip()})\n"
                else:
                    exec_bare = re.match(r"^(\s*)exec\s+([^\(].*)$", line)
                    if exec_bare:
                        indent, code = exec_bare.groups()
                        line = f"{indent}exec({code.rstrip('\r\n')})\n"

            # 5. Transform: raw_input(...) -> input(...)
            line = re.sub(r"\braw_input\s*\(", "input(", line)

            # 6. Transform: old octal integer literals (e.g. 0755 -> 0o755)
            line = re.sub(r"\b0([0-7]+)\b", r"0o\1", line)

            new_lines.append(line)

        return "".join(new_lines)
