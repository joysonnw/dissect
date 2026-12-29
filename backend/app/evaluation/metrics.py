"""
Evaluation metrics suite for code deobfuscation and program reconstruction:
- Exact Match
- Token BLEU (n-gram precision with brevity penalty)
- Token Precision, Recall, and F1
- Hierarchical AST Structural Similarity (parent-child transitions, statement sequences, node distribution)
- CFG Graph Node and Edge Similarity
- CodeBLEU composite (BLEU + AST structural similarity + identifier match)
- Semantic Behavioral Category Match Rate
- Syntax Validity Check
"""

import ast
import math
import difflib
import re
from typing import Dict, Any, List, Set, Tuple, Optional, Union
from collections import Counter


class ReconstructionMetrics:
    """Calculates code-level, structural, and semantic evaluation metrics."""

    @staticmethod
    def raw_exact_match(candidate: Optional[str], reference: Optional[str]) -> float:
        """
        Character-for-character raw string equality without stripping, trimming, or altering.
        Formula: 1.0 if candidate == reference else 0.0.
        """
        if candidate is None or reference is None:
            return 0.0
        return 1.0 if candidate == reference else 0.0

    @staticmethod
    def normalized_exact_match(candidate: Optional[str], reference: Optional[str]) -> float:
        """
        Normalized exact match comparison.
        Normalizes line endings (\r\n -> \n), strips trailing whitespace from each line,
        removes empty lines at start and end, collapses multiple consecutive blank lines,
        and verifies AST-level isomorphism (ast.unparse) if both are syntactically valid.
        Returns 1.0 if normalized representations are identical, else 0.0.
        """
        if candidate is None or reference is None:
            return 0.0

        def _normalize(s: str) -> str:
            lines = [line.rstrip() for line in s.replace("\r\n", "\n").splitlines()]
            while lines and not lines[0]:
                lines.pop(0)
            while lines and not lines[-1]:
                lines.pop()
            # Collapse multiple blank lines
            cleaned = []
            prev_blank = False
            for line in lines:
                if not line:
                    if not prev_blank:
                        cleaned.append("")
                    prev_blank = True
                else:
                    cleaned.append(line)
                    prev_blank = False
            return "\n".join(cleaned)

        if _normalize(candidate) == _normalize(reference):
            return 1.0

        # AST unparse canonical check
        try:
            c_ast = ast.parse(candidate)
            r_ast = ast.parse(reference)
            if ast.unparse(c_ast).strip() == ast.unparse(r_ast).strip():
                return 1.0
        except Exception:
            pass

        return 0.0

    @staticmethod
    def exact_match(candidate: str, reference: str) -> float:
        """
        Standard stripped exact match. Maintained for backwards-compatibility.
        Returns 1.0 if candidate.strip() == reference.strip(), else 0.0.
        """
        if candidate is None or reference is None:
            return 0.0
        return 1.0 if candidate.strip() == reference.strip() else 0.0

    @staticmethod
    def syntax_validity(code: str) -> Tuple[bool, Optional[str]]:
        """
        Parses source code using Python's AST parser without execution.
        Returns (is_valid: bool, error_message: Optional[str]).
        """
        if not code or not code.strip():
            return False, "Empty source code"
        try:
            ast.parse(code)
            return True, None
        except SyntaxError as e:
            return False, f"SyntaxError at line {e.lineno}, col {e.offset}: {e.msg}"
        except Exception as e:
            return False, f"ParseException: {str(e)}"

    @staticmethod
    def syntax_validity_detailed(code: Optional[str]) -> Dict[str, Any]:
        """
        Comprehensive syntax parser returning error categorization, message, line, and column.
        Guarantees zero-execution static parsing only.
        """
        if code is None or not code.strip():
            return {
                "is_valid": False,
                "error_type": "EmptyCodeError",
                "error_message": "Source code is empty or whitespace-only",
                "error_line": None,
                "error_col": None,
            }
        try:
            ast.parse(code)
            return {
                "is_valid": True,
                "error_type": None,
                "error_message": None,
                "error_line": None,
                "error_col": None,
            }
        except IndentationError as ie:
            return {
                "is_valid": False,
                "error_type": "IndentationError",
                "error_message": f"IndentationError line {ie.lineno}, col {ie.offset}: {ie.msg}",
                "error_line": ie.lineno,
                "error_col": ie.offset,
            }
        except TabError as te:
            return {
                "is_valid": False,
                "error_type": "TabError",
                "error_message": f"TabError line {te.lineno}, col {te.offset}: {te.msg}",
                "error_line": te.lineno,
                "error_col": te.offset,
            }
        except SyntaxError as se:
            return {
                "is_valid": False,
                "error_type": "SyntaxError",
                "error_message": f"SyntaxError line {se.lineno}, col {se.offset}: {se.msg}",
                "error_line": se.lineno,
                "error_col": se.offset,
            }
        except Exception as ex:
            return {
                "is_valid": False,
                "error_type": type(ex).__name__,
                "error_message": f"ParseException: {str(ex)}",
                "error_line": None,
                "error_col": None,
            }

    @staticmethod
    def token_sequence_similarity(candidate: Optional[str], reference: Optional[str]) -> float:
        """
        Calculates token-level sequence similarity ratio using difflib.SequenceMatcher.
        Extracts Python identifiers, keywords, literals, and operators into a consistent token stream.
        Formula: 2.0 * M / T where M is matching token blocks and T is total tokens.
        Limitations: Order-sensitive; does not account for variable alpha-renaming.
        """
        if not candidate or not reference:
            return 0.0

        tok_pattern = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*|\d+|[+\-*/%&|^~=<>!]=?|[(),:;.[\]{}]|'[^']*'|\"[^\"]*\"")
        c_toks = tok_pattern.findall(candidate)
        r_toks = tok_pattern.findall(reference)

        if not c_toks or not r_toks:
            return 0.0

        matcher = difflib.SequenceMatcher(None, c_toks, r_toks)
        return round(matcher.ratio(), 4)

    @staticmethod
    def sacre_bleu(candidate: Optional[str], reference: Optional[str]) -> float:
        """
        Calculates SacreBLEU score (normalized to [0.0, 1.0]) using the official sacrebleu library.
        Limitations: Standard BLEU penalizes semantically valid identifier renaming.
        """
        if not candidate or not reference:
            return 0.0
        try:
            import sacrebleu
            res = sacrebleu.sentence_bleu(candidate.strip(), [reference.strip()])
            return round(res.score / 100.0, 4)
        except Exception:
            return ReconstructionMetrics.token_bleu(candidate, reference)

    @classmethod
    def token_similarity_suite(cls, candidate: Optional[str], reference: Optional[str]) -> Dict[str, float]:
        """
        Computes the complete suite of token-level similarity metrics:
        - sequence_similarity: SequenceMatcher ratio across lexical tokens
        - sacre_bleu: SacreBLEU metric normalized to [0.0, 1.0]
        - token_bleu: Internal 4-gram BLEU with brevity penalty
        - token_f1: Multiset token overlap F1 score
        - token_precision: Multiset precision
        - token_recall: Multiset recall
        - code_bleu: Composite score (token BLEU + AST structural + identifier match)
        """
        f1_res = cls.token_precision_recall_f1(candidate or "", reference or "")
        seq_sim = cls.token_sequence_similarity(candidate, reference)
        s_bleu = cls.sacre_bleu(candidate, reference)
        t_bleu = cls.token_bleu(candidate or "", reference or "")
        c_bleu = cls.code_bleu(candidate or "", reference or "")

        return {
            "token_sequence_similarity": seq_sim,
            "sacre_bleu": s_bleu,
            "token_bleu": t_bleu,
            "token_f1": f1_res["f1"],
            "token_precision": f1_res["precision"],
            "token_recall": f1_res["recall"],
            "code_bleu": c_bleu,
        }

    @staticmethod
    def token_bleu(candidate: str, reference: str, max_n: int = 4) -> float:
        """Computes multi-gram token BLEU score with brevity penalty."""
        if not candidate or not reference:
            return 0.0

        cand_tokens = candidate.split()
        ref_tokens = reference.split()

        if not cand_tokens or not ref_tokens:
            return 0.0

        precisions = []
        for n in range(1, max_n + 1):
            if len(cand_tokens) < n or len(ref_tokens) < n:
                precisions.append(0.0)
                continue

            cand_ngrams = [tuple(cand_tokens[i:i + n]) for i in range(len(cand_tokens) - n + 1)]
            ref_ngrams = [tuple(ref_tokens[i:i + n]) for i in range(len(ref_tokens) - n + 1)]

            ref_counts = Counter(ref_ngrams)
            cand_counts = Counter(cand_ngrams)
            clipped_matches = sum(min(count, ref_counts[ng]) for ng, count in cand_counts.items())
            precisions.append(clipped_matches / len(cand_ngrams))

        if any(p == 0.0 for p in precisions):
            geo_mean = 0.0
        else:
            geo_mean = (precisions[0] * precisions[1] * precisions[2] * precisions[3]) ** (1.0 / 4.0)

        # Brevity penalty
        c = len(cand_tokens)
        r = len(ref_tokens)
        if c == 0:
            bp = 0.0
        elif c > r:
            bp = 1.0
        else:
            bp = math.exp(1.0 - (r / c))

        return round(bp * geo_mean, 4)

    @staticmethod
    def token_precision_recall_f1(candidate: str, reference: str) -> Dict[str, float]:
        """
        Computes token-level precision, recall, and F1 score using multi-set token matching.
        """
        if not candidate or not reference:
            return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

        c_tokens = candidate.split()
        r_tokens = reference.split()

        if not c_tokens or not r_tokens:
            return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

        c_counts = Counter(c_tokens)
        r_counts = Counter(r_tokens)

        overlap = sum((c_counts & r_counts).values())
        precision = round(overlap / len(c_tokens), 4)
        recall = round(overlap / len(r_tokens), 4)

        if precision + recall > 0:
            f1 = round((2 * precision * recall) / (precision + recall), 4)
        else:
            f1 = 0.0

        return {"precision": precision, "recall": recall, "f1": f1}

    @classmethod
    def token_level_f1(cls, candidate: str, reference: str) -> float:
        """Returns the token-level F1 score directly."""
        return cls.token_precision_recall_f1(candidate, reference).get("f1", 0.0)

    @staticmethod
    def ast_similarity(candidate_ast: Optional[Dict[str, Any]], reference_ast: Optional[Dict[str, Any]]) -> float:
        """
        Legacy multiset Jaccard across node type frequencies.
        Maintained for backwards-compatibility. Prefer ast_structural_similarity.
        """
        if not candidate_ast or not reference_ast:
            return 0.0

        c_freq = Counter(candidate_ast.get("node_type_frequencies", {}))
        r_freq = Counter(reference_ast.get("node_type_frequencies", {}))

        intersection = sum((c_freq & r_freq).values())
        union = sum((c_freq | r_freq).values())
        return round(intersection / max(1, union), 4)

    @classmethod
    def ast_structural_similarity(
        cls,
        candidate: Union[str, ast.AST, Dict[str, Any], None],
        reference: Union[str, ast.AST, Dict[str, Any], None],
    ) -> float:
        """
        Principled structural similarity metric between candidate and reference ASTs.
        Considers tree hierarchy, parent-child transitions, statement sequence flow,
        and node type distributions.

        Components:
        1. Parent-Child Edge Bigrams (40%): Traverses (ParentNodeType -> ChildNodeType) edges.
        2. Statement Sequence Bigrams (30%): Preserves block-level control and execution flow.
        3. Node Type Multiset Overlap (20%): Normalized node frequency distribution.
        4. Depth & Complexity Ratio (10%): Ratio of maximum AST depths.

        Note: Identifier renaming (alpha-conversion) preserves structural isomorphism under
        this metric, while dead code elimination or block reordering legitimately alters structure.
        """
        c_tree = cls._to_ast(candidate)
        r_tree = cls._to_ast(reference)

        if c_tree is None or r_tree is None:
            return 0.0

        # 1. Extract Parent-Child Edge Bigrams
        c_edges = cls._extract_parent_child_edges(c_tree)
        r_edges = cls._extract_parent_child_edges(r_tree)

        edge_overlap = sum((c_edges & r_edges).values())
        edge_total = sum((c_edges | r_edges).values())
        edge_sim = edge_overlap / max(1, edge_total)

        # 2. Extract Statement Flow Bigrams
        c_stmt_bigrams = cls._extract_statement_bigrams(c_tree)
        r_stmt_bigrams = cls._extract_statement_bigrams(r_tree)

        if c_stmt_bigrams or r_stmt_bigrams:
            stmt_overlap = sum((c_stmt_bigrams & r_stmt_bigrams).values())
            stmt_total = sum((c_stmt_bigrams | r_stmt_bigrams).values())
            stmt_sim = stmt_overlap / max(1, stmt_total)
        else:
            stmt_sim = 1.0  # Both empty statement blocks

        # 3. Node Type Overlap
        c_nodes = Counter(type(n).__name__ for n in ast.walk(c_tree))
        r_nodes = Counter(type(n).__name__ for n in ast.walk(r_tree))

        node_overlap = sum((c_nodes & r_nodes).values())
        node_total = sum((c_nodes | r_nodes).values())
        node_sim = node_overlap / max(1, node_total)

        # 4. Depth & Complexity Ratio
        c_depth = cls._get_ast_depth(c_tree)
        r_depth = cls._get_ast_depth(r_tree)
        depth_ratio = min(c_depth, r_depth) / max(1, max(c_depth, r_depth))

        composite = (edge_sim * 0.40) + (stmt_sim * 0.30) + (node_sim * 0.20) + (depth_ratio * 0.10)
        return round(composite, 4)

    @classmethod
    def _to_ast(cls, item: Union[str, ast.AST, Dict[str, Any], None]) -> Optional[ast.AST]:
        if item is None:
            return None
        if isinstance(item, ast.AST):
            return item
        if isinstance(item, str):
            try:
                return ast.parse(item)
            except Exception:
                return None
        if isinstance(item, dict) and "source_code" in item:
            try:
                return ast.parse(item["source_code"])
            except Exception:
                return None
        return None

    @classmethod
    def _extract_parent_child_edges(cls, tree: ast.AST) -> Counter:
        edges = Counter()
        for parent in ast.walk(tree):
            p_name = type(parent).__name__
            for child in ast.iter_child_nodes(parent):
                c_name = type(child).__name__
                edges[(p_name, c_name)] += 1
        return edges

    @classmethod
    def _extract_statement_bigrams(cls, tree: ast.AST) -> Counter:
        bigrams = Counter()
        for node in ast.walk(tree):
            body = getattr(node, "body", None)
            if isinstance(body, list) and len(body) > 1:
                types = [type(stmt).__name__ for stmt in body if isinstance(stmt, ast.stmt)]
                for i in range(len(types) - 1):
                    bigrams[(types[i], types[i + 1])] += 1
        return bigrams

    @classmethod
    def _get_ast_depth(cls, node: ast.AST, current_depth: int = 1) -> int:
        children = list(ast.iter_child_nodes(node))
        if not children:
            return current_depth
        return max(cls._get_ast_depth(c, current_depth + 1) for c in children)

    @staticmethod
    def cfg_similarity(candidate_cfg: Optional[Dict[str, Any]], reference_cfg: Optional[Dict[str, Any]]) -> float:
        """Calculates graph node and edge density similarity."""
        if not candidate_cfg or not reference_cfg:
            return 0.0

        c_nodes = candidate_cfg.get("metrics", {}).get("node_count", 0)
        r_nodes = reference_cfg.get("metrics", {}).get("node_count", 0)
        c_edges = candidate_cfg.get("metrics", {}).get("edge_count", 0)
        r_edges = reference_cfg.get("metrics", {}).get("edge_count", 0)

        if r_nodes == 0:
            return 0.0

        node_ratio = min(c_nodes, r_nodes) / max(1, max(c_nodes, r_nodes))
        edge_ratio = min(c_edges, r_edges) / max(1, max(c_edges, r_edges))

        return round((node_ratio * 0.5) + (edge_ratio * 0.5), 4)

    @classmethod
    def code_bleu(
        cls,
        candidate: str,
        reference: str,
        candidate_ast: Optional[Dict[str, Any]] = None,
        reference_ast: Optional[Dict[str, Any]] = None,
    ) -> float:
        """
        CodeBLEU composite score combining:
        1. Token BLEU (40%)
        2. AST Structural Similarity (30%)
        3. Identifier matching (30%)
        """
        bleu = cls.token_bleu(candidate, reference)
        ast_sim = cls.ast_structural_similarity(candidate, reference)

        # Identifier overlap
        c_words = set(re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", candidate or ""))
        r_words = set(re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", reference or ""))
        id_overlap = len(c_words & r_words) / max(1, len(c_words | r_words))

        composite = (bleu * 0.40) + (ast_sim * 0.30) + (id_overlap * 0.30)
        return round(composite, 4)

    @staticmethod
    def behavior_match(candidate_behavior: Dict[str, Any], reference_behavior: Dict[str, Any]) -> float:
        """Compares operational behavior category presence between candidate and reference."""
        c_cats = set(candidate_behavior.get("neutral_behavior_categories", []))
        r_cats = set(reference_behavior.get("neutral_behavior_categories", []))
        if not r_cats and not c_cats:
            return 1.0  # Both pure computational
        return round(len(c_cats & r_cats) / max(1, len(c_cats | r_cats)), 4)
