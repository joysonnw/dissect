"""
Abstract Syntax Tree (AST) static analyzer for Python source code.
Parses AST structure, extracts syntactic metrics, tree depth, statement counts,
and outputs a hierarchical JSON tree suitable for interactive frontend visualization.
"""

import ast
from typing import Dict, Any, List, Optional
from collections import Counter


class ASTAnalyzer:
    """Performs static Abstract Syntax Tree analysis on Python source text."""

    @staticmethod
    def parse_to_tree_node(node: ast.AST, max_depth: int = 7, current_depth: int = 0) -> Dict[str, Any]:
        """Serializes an AST node and its children into a format for frontend tree rendering."""
        node_name = node.__class__.__name__
        label = node_name

        # Extract contextual label if available
        if isinstance(node, ast.FunctionDef):
            label = f"def {node.name}()"
        elif isinstance(node, ast.AsyncFunctionDef):
            label = f"async def {node.name}()"
        elif isinstance(node, ast.ClassDef):
            label = f"class {node.name}"
        elif isinstance(node, ast.Name):
            label = f"Name({node.id})"
        elif isinstance(node, ast.Constant):
            val_str = str(node.value)
            if len(val_str) > 20:
                val_str = val_str[:17] + "..."
            label = f"Constant({val_str})"
        elif isinstance(node, ast.Call):
            func_name = getattr(node.func, "id", getattr(node.func, "attr", "Call"))
            label = f"Call({func_name})"
        elif isinstance(node, ast.Attribute):
            label = f"Attr(.{node.attr})"
        elif isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
            label = f"Import({', '.join(names)})"
        elif isinstance(node, ast.ImportFrom):
            label = f"From {node.module or ''} Import"

        result: Dict[str, Any] = {
            "name": label,
            "type": node_name,
            "lineno": getattr(node, "lineno", None),
            "col_offset": getattr(node, "col_offset", None),
        }

        if current_depth >= max_depth:
            child_count = sum(1 for _ in ast.iter_child_nodes(node))
            if child_count > 0:
                result["children"] = [{"name": f"... ({child_count} more nodes)", "type": "Truncated"}]
            return result

        children = []
        for child in ast.iter_child_nodes(node):
            children.append(ASTAnalyzer.parse_to_tree_node(child, max_depth, current_depth + 1))
        
        if children:
            result["children"] = children
            
        return result

    @classmethod
    def analyze(cls, source_code: str) -> Dict[str, Any]:
        try:
            tree = ast.parse(source_code)
        except SyntaxError as e:
            return {
                "success": False,
                "error": f"SyntaxError at line {e.lineno}, col {e.offset}: {e.msg}",
                "lineno": e.lineno,
                "offset": e.offset,
                "is_valid_python": False,
            }

        node_types = Counter()
        functions: List[Dict[str, Any]] = []
        classes: List[str] = []
        imports: List[str] = []
        calls: List[str] = []
        max_depth = 0

        def traverse(node: ast.AST, depth: int):
            nonlocal max_depth
            if depth > max_depth:
                max_depth = depth
            node_types[node.__class__.__name__] += 1

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append({
                    "name": node.name,
                    "lineno": node.lineno,
                    "args": [arg.arg for arg in node.args.args],
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                    "num_statements": len(node.body),
                })
            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for alias in node.names:
                    imports.append(f"{mod}.{alias.name}" if mod else alias.name)
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    calls.append(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    calls.append(node.func.attr)

            for child in ast.iter_child_nodes(node):
                traverse(child, depth + 1)

        traverse(tree, 1)

        total_nodes = sum(node_types.values())
        branch_count = node_types["If"] + node_types["Match"]
        loop_count = node_types["For"] + node_types["While"]
        try_count = node_types["Try"] + node_types["TryStar"]

        # Approximate cyclomatic complexity: 1 + decision points (If, For, While, ExceptHandler, And, Or)
        cyclomatic = 1 + branch_count + loop_count + node_types["ExceptHandler"] + node_types["BoolOp"]

        serialized_tree = cls.parse_to_tree_node(tree, max_depth=6)

        return {
            "success": True,
            "is_valid_python": True,
            "total_nodes": total_nodes,
            "max_tree_depth": max_depth,
            "cyclomatic_complexity": cyclomatic,
            "structural_counts": {
                "functions": len(functions),
                "classes": len(classes),
                "loops": loop_count,
                "conditionals": branch_count,
                "exception_blocks": try_count,
                "imports": len(imports),
                "calls": len(calls),
            },
            "node_type_frequencies": dict(node_types),
            "functions": functions,
            "classes": classes,
            "imports": sorted(list(set(imports))),
            "top_calls": [item for item, _ in Counter(calls).most_common(15)],
            "tree_visualization_data": serialized_tree,
        }
