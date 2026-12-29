"""
Lexical and token-level static analyzer for Python source code.
Uses Python's standard tokenize module to compute structural token distributions,
identifier entropy, string statistics, and lexical complexity metrics.
"""

import io
import math
import tokenize
from typing import Dict, Any, List, Set
from collections import Counter


def calculate_shannon_entropy(data: str) -> float:
    """Calculates Shannon entropy of an identifier or string."""
    if not data:
        return 0.0
    counter = Counter(data)
    total = len(data)
    entropy = -sum((cnt / total) * math.log2(cnt / total) for cnt in counter.values())
    return round(entropy, 4)


class LexicalAnalyzer:
    """Performs static lexical analysis on Python source text."""

    @staticmethod
    def analyze(source_code: str) -> Dict[str, Any]:
        lines = source_code.splitlines()
        total_lines = len(lines)
        blank_lines = sum(1 for line in lines if not line.strip())
        comment_lines = 0

        tokens: List[Dict[str, Any]] = []
        token_types = Counter()
        identifiers: List[str] = []
        string_literals: List[str] = []
        numeric_constants: List[str] = []
        keywords: Counter = Counter()
        operators: Counter = Counter()

        try:
            tok_gen = tokenize.tokenize(io.BytesIO(source_code.encode("utf-8")).readline)
            for tok in tok_gen:
                tok_name = tokenize.tok_name.get(tok.type, str(tok.type))
                token_types[tok_name] += 1
                
                if tok.type == tokenize.COMMENT:
                    comment_lines += 1
                elif tok.type == tokenize.NAME:
                    import keyword
                    if keyword.iskeyword(tok.string):
                        keywords[tok.string] += 1
                    else:
                        identifiers.append(tok.string)
                elif tok.type == tokenize.STRING:
                    string_literals.append(tok.string)
                elif tok.type == tokenize.NUMBER:
                    numeric_constants.append(tok.string)
                elif tok.type == tokenize.OP:
                    operators[tok.string] += 1

                # Keep a sampled list of tokens for inspection
                if len(tokens) < 300:
                    tokens.append({
                        "type": tok_name,
                        "string": tok.string[:50],  # truncated for safety
                        "start": tok.start,
                        "end": tok.end,
                    })
        except Exception as e:
            return {
                "success": False,
                "error": f"Tokenization error: {str(e)}",
                "total_lines": total_lines,
            }

        # Identifier metrics
        unique_identifiers = list(set(identifiers))
        avg_id_len = (sum(len(i) for i in identifiers) / len(identifiers)) if identifiers else 0.0
        avg_id_entropy = (sum(calculate_shannon_entropy(i) for i in unique_identifiers) / len(unique_identifiers)) if unique_identifiers else 0.0
        
        # Obfuscation indicator: identifiers with suspicious hex patterns or high entropy
        mangled_ids = [
            i for i in unique_identifiers 
            if (i.startswith("_0x") or (len(i) > 10 and any(c.isdigit() for c in i) and calculate_shannon_entropy(i) > 3.7) or (len(i) <= 2 and not i.isalpha()))
        ]
        mangled_ratio = (len(mangled_ids) / len(unique_identifiers)) if unique_identifiers else 0.0

        # String metrics
        total_str_len = sum(len(s) for s in string_literals)
        avg_str_len = (total_str_len / len(string_literals)) if string_literals else 0.0
        encoded_str_candidates = [
            s for s in string_literals 
            if any(marker in s.lower() for marker in ["base64", "x\\", "\\x", "\\u"]) or len(s) > 100
        ]

        return {
            "success": True,
            "total_lines": total_lines,
            "blank_lines": blank_lines,
            "comment_lines": comment_lines,
            "code_lines": max(0, total_lines - blank_lines - comment_lines),
            "total_tokens": sum(token_types.values()),
            "token_type_counts": dict(token_types),
            "identifier_metrics": {
                "total_count": len(identifiers),
                "unique_count": len(unique_identifiers),
                "average_length": round(avg_id_len, 2),
                "average_entropy": round(avg_id_entropy, 3),
                "mangled_count": len(mangled_ids),
                "mangled_ratio": round(mangled_ratio, 3),
            },
            "string_metrics": {
                "total_count": len(string_literals),
                "average_length": round(avg_str_len, 2),
                "encoded_or_long_count": len(encoded_str_candidates),
            },
            "numeric_constants_count": len(numeric_constants),
            "unique_keywords": dict(keywords),
            "top_operators": dict(operators.most_common(10)),
            "tokens_sample": tokens[:100],
        }
