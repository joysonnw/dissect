"""
Deterministic program parsing and structured representation module for Python source code.
Extracts token distributions, AST hierarchies, imports, functions, classes, calls,
literals, strings, control structures, and operational hooks without code execution.
"""

import ast
import io
import math
import tokenize
from typing import Dict, Any, List, Set, Optional
from collections import Counter

from backend.app.analysis.syntax_normalizer import SyntaxNormalizer


def calculate_shannon_entropy(data: str) -> float:
    """Calculates Shannon entropy of an identifier or string."""
    if not data:
        return 0.0
    counter = Counter(data)
    total = len(data)
    entropy = -sum((cnt / total) * math.log2(cnt / total) for cnt in counter.values())
    return round(entropy, 4)


class ProgramParser:
    """Performs deterministic static parsing and extracts structured program representations."""

    FILE_SIGNATURES = {
        "open", "read", "write", "close", "readline", "readlines", "seek",
        "os.remove", "os.unlink", "os.rename", "os.mkdir", "os.makedirs",
        "shutil.copy", "shutil.move", "shutil.rmtree", "pathlib.Path"
    }

    NETWORK_SIGNATURES = {
        "socket.socket", "socket.connect", "socket.bind", "socket.listen", "socket.send", "socket.sendall",
        "urllib.request.urlopen", "urllib2.urlopen", "urllib2.Request", "urllib.urlopen",
        "urllib.urlretrieve", "urllib.urlencode",
        "requests.get", "requests.post", "requests.put", "requests.delete",
        "http.client.HTTPConnection", "httpx.get", "httpx.post",
        "aiohttp.ClientSession", "paramiko.SSHClient",
        "smtplib.SMTP", "smtplib.SMTP_SSL", "server.connect", "server.sendmail",
        "ftplib.FTP", "ftplib.FTP_TLS", "ft.storbinary", "ft.storlines"
    }

    PROCESS_SIGNATURES = {
        "os.system", "os.popen", "os.spawn", "os.exec", "subprocess.run",
        "subprocess.Popen", "subprocess.call", "subprocess.check_output",
        "multiprocessing.Process", "threading.Thread"
    }

    KEYLOGGER_SIGNATURES = {
        "pyHook.HookManager", "HookManager", "HookKeyboard", "HookMouse",
        "pythoncom.PumpMessages", "PumpMessages", "pynput.keyboard.Listener",
        "pynput.mouse.Listener", "keyboard.on_press", "keyboard.hook",
        "keyboard.record", "ctypes.windll.user32.GetAsyncKeyState",
        "ctypes.windll.user32.SetWindowsHookExA", "ctypes.windll.user32.SetWindowsHookExW",
        "ctypes.windll.user32.GetKeyState", "win32api.GetAsyncKeyState",
        "win32api.GetKeyState", "GetAsyncKeyState", "SetWindowsHookEx"
    }

    ENCODING_SIGNATURES = {
        "base64.b64decode", "base64.b64encode", "base64.b32decode", "base64.b16decode",
        "hashlib.md5", "hashlib.sha1", "hashlib.sha256", "hashlib.sha512",
        "binascii.hexlify", "binascii.unhexlify", "bytes.fromhex", "zlib.decompress",
        "zlib.compress", "gzip.decompress"
    }

    PERSISTENCE_SIGNATURES = {
        "winreg.SetValueEx", "winreg.CreateKey", "winreg.OpenKey", "winreg.SetKey",
        "crontab", "startup"
    }

    DISCOVERY_SIGNATURES = {
        "socket.gethostname", "socket.gethostbyname", "platform.system", "platform.node",
        "platform.release", "platform.uname", "os.listdir", "os.walk", "psutil.process_iter",
        "getpass.getuser", "os.environ", "os.getenv", "sys.argv",
        "win32gui.ShowWindow", "win32console.GetConsoleWindow", "win32event.CreateMutex",
        "win32api.GetLastError"
    }

    DYNAMIC_EXEC_SIGNATURES = {
        "eval", "exec", "compile", "__import__", "getattr", "setattr", "delattr"
    }

    CRYPTO_SIGNATURES = {
        "AES.new", "DES.new", "DES3.new", "ARC4.new", "Blowfish.new", "Cipher", "Fernet",
        "encryptor.encrypt", "cipher.encrypt", "f.encrypt", "pk.encrypt", "RSA.importKey",
        "RSA.generate", "SHA256.new", "MD5.new"
    }

    DESTRUCTIVE_SIGNATURES = {
        "os.remove", "os.unlink", "shutil.rmtree", "pathlib.Path.unlink"
    }

    @classmethod
    def parse(cls, source_code: str) -> Dict[str, Any]:
        """
        Deterministically parses source code and returns a comprehensive structured representation.
        Safely normalizes legacy Python 2 idioms if AST parsing fails.
        """
        norm_code, was_normalized, _ = SyntaxNormalizer.normalize_if_needed(source_code)
        target_code = norm_code if was_normalized else source_code

        lines = target_code.splitlines()
        total_lines = len(lines)
        code_lines = sum(1 for line in lines if line.strip() and not line.strip().startswith("#"))
        comment_lines = sum(1 for line in lines if line.strip().startswith("#"))

        # 1. Lexical Tokenization
        tokens_summary = cls._tokenize_source(target_code)

        # 2. AST Parsing
        ast_result = cls._parse_ast(target_code)

        # 3. Combine into structured representation
        return {
            "language": "python",
            "syntax_valid": ast_result["syntax_valid"],
            "ast_available": ast_result["ast_available"],
            "normalized_from_legacy": was_normalized,
            "total_lines": total_lines,
            "code_lines": code_lines,
            "comment_lines": comment_lines,
            "tokens_count": tokens_summary.get("total_tokens", 0),
            "imports": ast_result.get("imports", []),
            "functions": ast_result.get("functions", []),
            "classes": ast_result.get("classes", []),
            "calls": ast_result.get("calls", []),
            "strings": ast_result.get("strings", []),
            "literals": ast_result.get("literals", []),
            "control_flow": ast_result.get("control_flow", {}),
            "dynamic_execution": ast_result.get("dynamic_execution", []),
            "file_operations": ast_result.get("file_operations", []),
            "network_operations": ast_result.get("network_operations", []),
            "process_operations": ast_result.get("process_operations", []),
            "keylogger_operations": ast_result.get("keylogger_operations", []),
            "encoding_operations": ast_result.get("encoding_operations", []),
            "persistence_operations": ast_result.get("persistence_operations", []),
            "discovery_operations": ast_result.get("discovery_operations", []),
            "crypto_operations": ast_result.get("crypto_operations", []),
            "destructive_operations": ast_result.get("destructive_operations", []),
            "suspicious_apis": ast_result.get("suspicious_apis", []),
            "lexical_metrics": tokens_summary,
            "source_code": source_code,
            "error": ast_result.get("error"),
        }

    @classmethod
    def _tokenize_source(cls, source_code: str) -> Dict[str, Any]:
        """Tokenizes Python source code using Python's tokenize module."""
        token_types = Counter()
        identifiers: List[str] = []
        string_literals: List[str] = []
        numeric_constants: List[str] = []
        keywords: Counter = Counter()
        total_tokens = 0

        try:
            tok_gen = tokenize.tokenize(io.BytesIO(source_code.encode("utf-8")).readline)
            for tok in tok_gen:
                if tok.type in (tokenize.ENCODING, tokenize.ENDMARKER):
                    continue
                total_tokens += 1
                tok_name = tokenize.tok_name.get(tok.type, str(tok.type))
                token_types[tok_name] += 1

                if tok.type == tokenize.NAME:
                    import keyword
                    if keyword.iskeyword(tok.string):
                        keywords[tok.string] += 1
                    else:
                        identifiers.append(tok.string)
                elif tok.type == tokenize.STRING:
                    string_literals.append(tok.string)
                elif tok.type == tokenize.NUMBER:
                    numeric_constants.append(tok.string)
        except Exception:
            pass

        unique_ids = list(set(identifiers))
        avg_id_len = sum(len(i) for i in identifiers) / max(1, len(identifiers))
        avg_entropy = sum(calculate_shannon_entropy(i) for i in unique_ids) / max(1, len(unique_ids))
        mangled_ids = [
            i for i in unique_ids
            if i.startswith("_0x") or (len(i) > 8 and any(c.isdigit() for c in i) and calculate_shannon_entropy(i) > 3.6)
        ]
        mangled_ratio = len(mangled_ids) / max(1, len(unique_ids))

        return {
            "total_tokens": total_tokens,
            "token_types": dict(token_types),
            "identifier_count": len(identifiers),
            "unique_identifiers": len(unique_ids),
            "average_identifier_length": round(avg_id_len, 2),
            "average_identifier_entropy": round(avg_entropy, 3),
            "mangled_identifiers_count": len(mangled_ids),
            "mangled_ratio": round(mangled_ratio, 3),
            "string_literals_count": len(string_literals),
            "numeric_constants_count": len(numeric_constants),
        }

    @classmethod
    def _parse_ast(cls, source_code: str) -> Dict[str, Any]:
        """Traverses AST to extract structured syntactic elements and API calls."""
        try:
            tree = ast.parse(source_code)
            syntax_valid = True
            ast_available = True
            error = None
        except SyntaxError as e:
            syntax_valid = False
            ast_available = False
            error = f"SyntaxError at line {e.lineno}, col {e.offset}: {e.msg}"
            tree = None

        imports: List[Dict[str, Any]] = []
        functions: List[Dict[str, Any]] = []
        classes: List[Dict[str, Any]] = []
        calls: List[Dict[str, Any]] = []
        strings: List[Dict[str, Any]] = []
        literals: List[Dict[str, Any]] = []
        
        dynamic_execution: List[Dict[str, Any]] = []
        file_operations: List[Dict[str, Any]] = []
        network_operations: List[Dict[str, Any]] = []
        process_operations: List[Dict[str, Any]] = []
        keylogger_operations: List[Dict[str, Any]] = []
        encoding_operations: List[Dict[str, Any]] = []
        persistence_operations: List[Dict[str, Any]] = []
        discovery_operations: List[Dict[str, Any]] = []
        crypto_operations: List[Dict[str, Any]] = []
        destructive_operations: List[Dict[str, Any]] = []
        suspicious_apis: List[Dict[str, Any]] = []

        branches_count = 0
        loops_count = 0
        try_blocks_count = 0
        max_depth = 0
        total_ast_nodes = 0

        if tree is not None:
            def walk_ast(node: ast.AST, depth: int):
                nonlocal max_depth, total_ast_nodes, branches_count, loops_count, try_blocks_count
                total_ast_nodes += 1
                if depth > max_depth:
                    max_depth = depth

                # Imports
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append({"module": alias.name, "alias": alias.asname, "lineno": node.lineno})
                elif isinstance(node, ast.ImportFrom):
                    imports.append({"module": node.module or "", "names": [a.name for a in node.names], "lineno": node.lineno})

                # Functions
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append({
                        "name": node.name,
                        "args": [arg.arg for arg in node.args.args],
                        "lineno": node.lineno,
                        "docstring": ast.get_docstring(node),
                        "num_statements": len(node.body),
                        "is_async": isinstance(node, ast.AsyncFunctionDef),
                    })

                # Classes
                elif isinstance(node, ast.ClassDef):
                    classes.append({
                        "name": node.name,
                        "bases": [cls._resolve_name(b) for b in node.bases],
                        "lineno": node.lineno,
                        "methods": [m.name for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))],
                    })

                # Control Flow
                elif isinstance(node, (ast.If, ast.IfExp)):
                    branches_count += 1
                elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
                    loops_count += 1
                elif isinstance(node, ast.Try):
                    try_blocks_count += 1

                # Strings and Literals
                elif isinstance(node, ast.Constant):
                    val = node.value
                    if isinstance(val, str):
                        ent = calculate_shannon_entropy(val)
                        is_hex = bool(len(val) > 16 and all(c in "0123456789abcdefABCDEF" for c in val))
                        is_b64 = bool(len(val) > 16 and (len(val) % 4 == 0) and all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=\n\r" for c in val))
                        strings.append({
                            "value": val[:100],
                            "length": len(val),
                            "entropy": ent,
                            "is_hex_candidate": is_hex,
                            "is_base64_candidate": is_b64,
                            "lineno": getattr(node, "lineno", None),
                        })
                    else:
                        literals.append({
                            "type": type(val).__name__,
                            "value": str(val)[:50],
                            "lineno": getattr(node, "lineno", None),
                        })

                # Calls
                elif isinstance(node, ast.Call):
                    call_name = cls._resolve_name(node.func)
                    if call_name:
                        call_entry = {
                            "name": call_name,
                            "args_count": len(node.args),
                            "lineno": getattr(node, "lineno", None),
                        }
                        calls.append(call_entry)

                        # Categorize call
                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.DYNAMIC_EXEC_SIGNATURES):
                            dynamic_execution.append(call_entry)
                            suspicious_apis.append({**call_entry, "category": "Dynamic Execution"})

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.FILE_SIGNATURES):
                            file_operations.append(call_entry)

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.NETWORK_SIGNATURES):
                            network_operations.append(call_entry)
                            suspicious_apis.append({**call_entry, "category": "Network Communication"})

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.PROCESS_SIGNATURES):
                            process_operations.append(call_entry)
                            suspicious_apis.append({**call_entry, "category": "Process / Command Execution"})

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.KEYLOGGER_SIGNATURES):
                            keylogger_operations.append(call_entry)
                            suspicious_apis.append({**call_entry, "category": "Input Capture / Keylogging"})

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.ENCODING_SIGNATURES):
                            encoding_operations.append(call_entry)

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.PERSISTENCE_SIGNATURES):
                            persistence_operations.append(call_entry)
                            suspicious_apis.append({**call_entry, "category": "Persistence Modification"})

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.DISCOVERY_SIGNATURES):
                            discovery_operations.append(call_entry)

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.CRYPTO_SIGNATURES):
                            crypto_operations.append(call_entry)

                        if any(call_name == sig or call_name.endswith("." + sig) for sig in cls.DESTRUCTIVE_SIGNATURES):
                            destructive_operations.append(call_entry)

                for child in ast.iter_child_nodes(node):
                    walk_ast(child, depth + 1)

            walk_ast(tree, 1)

        control_flow = {
            "branches_count": branches_count,
            "loops_count": loops_count,
            "try_blocks_count": try_blocks_count,
            "max_tree_depth": max_depth,
            "total_ast_nodes": total_ast_nodes,
            "cyclomatic_complexity": 1 + branches_count + loops_count + try_blocks_count,
        }

        return {
            "syntax_valid": syntax_valid,
            "ast_available": ast_available,
            "error": error,
            "imports": imports,
            "functions": functions,
            "classes": classes,
            "calls": calls,
            "strings": strings,
            "literals": literals,
            "control_flow": control_flow,
            "dynamic_execution": dynamic_execution,
            "file_operations": file_operations,
            "network_operations": network_operations,
            "process_operations": process_operations,
            "keylogger_operations": keylogger_operations,
            "encoding_operations": encoding_operations,
            "persistence_operations": persistence_operations,
            "discovery_operations": discovery_operations,
            "crypto_operations": crypto_operations,
            "destructive_operations": destructive_operations,
            "suspicious_apis": suspicious_apis,
        }

    @staticmethod
    def _resolve_name(node: ast.AST) -> str:
        """Resolves AST expression to full qualified name."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            base = ProgramParser._resolve_name(node.value)
            return f"{base}.{node.attr}" if base else node.attr
        elif isinstance(node, ast.Call):
            return ProgramParser._resolve_name(node.func)
        return ""
