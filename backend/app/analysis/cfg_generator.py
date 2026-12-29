"""
Control Flow Graph (CFG) generator for Python source code.
Uses AST traversal and NetworkX to build a directed graph of basic blocks,
branch decisions, loops, and termination points for structural analysis and UI rendering.
"""

import ast
import networkx as nx
from typing import Dict, Any, List, Tuple, Optional


class Block:
    def __init__(self, block_id: str, label: str, block_type: str = "statement"):
        self.block_id = block_id
        self.label = label
        self.block_type = block_type  # 'entry', 'exit', 'statement', 'branch', 'loop', 'call'
        self.statements: List[str] = []
        self.lineno: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.block_id,
            "label": self.label,
            "type": self.block_type,
            "statements": self.statements[:5],
            "lineno": self.lineno,
        }


class CFGGenerator:
    """Generates Control Flow Graphs from Python Abstract Syntax Trees."""

    def __init__(self):
        self.graph = nx.DiGraph()
        self._block_counter = 0

    def _next_id(self, prefix: str = "B") -> str:
        self._block_counter += 1
        return f"{prefix}_{self._block_counter}"

    def build_cfg(self, source_code: str) -> Dict[str, Any]:
        try:
            tree = ast.parse(source_code)
        except SyntaxError as e:
            return {
                "success": False,
                "error": f"Cannot construct CFG: SyntaxError at line {e.lineno}",
                "nodes": [],
                "edges": [],
            }

        self.graph.clear()
        self._block_counter = 0

        entry_id = "ENTRY"
        exit_id = "EXIT"

        self.graph.add_node(entry_id, label="[Program Entry]", type="entry", lineno=1)
        self.graph.add_node(exit_id, label="[Program Exit]", type="exit", lineno=None)

        current_head = entry_id

        # Walk through top-level statements
        current_head = self._process_statement_list(tree.body, current_head, exit_id)

        if current_head and current_head != exit_id:
            self.graph.add_edge(current_head, exit_id, label="fallthrough")

        # Extract nodes and edges with layout coordinate hints for frontend
        nodes_data = []
        edges_data = []

        for node_id, data in self.graph.nodes(data=True):
            nodes_data.append({
                "id": node_id,
                "label": data.get("label", node_id),
                "type": data.get("type", "statement"),
                "lineno": data.get("lineno"),
            })

        for u, v, data in self.graph.edges(data=True):
            edges_data.append({
                "source": u,
                "target": v,
                "label": data.get("label", ""),
                "type": data.get("type", "normal"),
            })

        # Calculate graph metrics
        num_nodes = self.graph.number_of_nodes()
        num_edges = self.graph.number_of_edges()
        density = round(nx.density(self.graph), 4) if num_nodes > 1 else 0.0
        
        # Check for cycles (loops)
        has_cycles = not nx.is_directed_acyclic_graph(self.graph) if num_nodes > 0 else False

        return {
            "success": True,
            "metrics": {
                "node_count": num_nodes,
                "edge_count": num_edges,
                "graph_density": density,
                "has_cycles": has_cycles,
                "entry_node": entry_id,
                "exit_node": exit_id,
            },
            "nodes": nodes_data,
            "edges": edges_data,
        }

    def _process_statement_list(self, stmts: List[ast.stmt], prev_node: str, exit_node: str) -> str:
        current = prev_node
        for stmt in stmts:
            current = self._process_stmt(stmt, current, exit_node)
            if current is None:
                break
        return current

    def _process_stmt(self, stmt: ast.stmt, prev_node: str, exit_node: str) -> Optional[str]:
        if isinstance(stmt, ast.If):
            branch_id = self._next_id("IF")
            test_desc = ast.unparse(stmt.test) if hasattr(ast, "unparse") else "condition"
            self.graph.add_node(branch_id, label=f"if {test_desc[:25]}", type="branch", lineno=stmt.lineno)
            self.graph.add_edge(prev_node, branch_id, label="")

            # True branch
            then_block = self._next_id("THEN")
            self.graph.add_node(then_block, label="[True Branch]", type="statement", lineno=stmt.body[0].lineno if stmt.body else None)
            self.graph.add_edge(branch_id, then_block, label="True", type="branch_true")
            then_end = self._process_statement_list(stmt.body, then_block, exit_node)

            # False branch
            else_end = branch_id
            if stmt.orelse:
                else_block = self._next_id("ELSE")
                self.graph.add_node(else_block, label="[False Branch]", type="statement", lineno=stmt.orelse[0].lineno)
                self.graph.add_edge(branch_id, else_block, label="False", type="branch_false")
                else_end = self._process_statement_list(stmt.orelse, else_block, exit_node)

            # Join point
            join_id = self._next_id("JOIN")
            self.graph.add_node(join_id, label="[Merge Point]", type="join", lineno=None)
            if then_end:
                self.graph.add_edge(then_end, join_id, label="")
            if else_end:
                self.graph.add_edge(else_end, join_id, label="")

            return join_id

        elif isinstance(stmt, (ast.For, ast.While)):
            loop_id = self._next_id("LOOP")
            is_for = isinstance(stmt, ast.For)
            loop_label = f"for loop (L{stmt.lineno})" if is_for else f"while loop (L{stmt.lineno})"
            self.graph.add_node(loop_id, label=loop_label, type="loop", lineno=stmt.lineno)
            self.graph.add_edge(prev_node, loop_id, label="")

            body_block = self._next_id("LOOP_BODY")
            self.graph.add_node(body_block, label="[Loop Iteration]", type="statement", lineno=stmt.body[0].lineno if stmt.body else None)
            self.graph.add_edge(loop_id, body_block, label="Iterate")
            body_end = self._process_statement_list(stmt.body, body_block, exit_node)

            if body_end:
                # Back edge to loop header
                self.graph.add_edge(body_end, loop_id, label="Repeat", type="back_edge")

            # Loop exit
            after_loop = self._next_id("AFTER_LOOP")
            self.graph.add_node(after_loop, label="[Exit Loop]", type="statement", lineno=None)
            self.graph.add_edge(loop_id, after_loop, label="Done")
            return after_loop

        elif isinstance(stmt, ast.FunctionDef):
            func_id = self._next_id(f"FUNC_{stmt.name}")
            self.graph.add_node(func_id, label=f"def {stmt.name}()", type="function", lineno=stmt.lineno)
            self.graph.add_edge(prev_node, func_id, label="")
            # Process function body separately
            self._process_statement_list(stmt.body, func_id, exit_node)
            return func_id

        elif isinstance(stmt, (ast.Return, ast.Raise)):
            term_id = self._next_id("TERMINAL")
            t_label = "return" if isinstance(stmt, ast.Return) else "raise"
            self.graph.add_node(term_id, label=f"{t_label} (L{stmt.lineno})", type="terminal", lineno=stmt.lineno)
            self.graph.add_edge(prev_node, term_id, label="")
            self.graph.add_edge(term_id, exit_node, label="terminate")
            return None  # dead code follows

        else:
            # Standard statement block
            stmt_id = self._next_id("STMT")
            try:
                line_snippet = ast.unparse(stmt)[:30] if hasattr(ast, "unparse") else stmt.__class__.__name__
            except Exception:
                line_snippet = stmt.__class__.__name__
            self.graph.add_node(stmt_id, label=line_snippet, type="statement", lineno=getattr(stmt, "lineno", None))
            self.graph.add_edge(prev_node, stmt_id, label="")
            return stmt_id
