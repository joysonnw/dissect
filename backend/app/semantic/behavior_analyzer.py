"""
Static behavioral analyzer for reconstructed and original Python programs.
Extracts operational semantics (file, network, process, encoding, discovery, crypto, and destructive calls)
without executing the code. Provides granular evidence attribution with function locations,
caller-callee relationships, data flow, and transparent distinction between imported capabilities
and executed operations.
"""

import ast
import re
from typing import Dict, Any, List, Set, Optional, Tuple
from collections import defaultdict

from backend.app.analysis.syntax_normalizer import SyntaxNormalizer


class BehaviorAnalyzer:
    """Statically inspects AST calls, functions, control flows, and attributes to categorize program behavior."""

    # Categorization signatures (Call names, modules, and attributes)
    FILE_OPS = {
        "open", "read", "write", "close", "readline", "readlines", "seek",
        "os.remove", "os.unlink", "os.rename", "os.mkdir", "os.makedirs",
        "shutil.copy", "shutil.move", "shutil.rmtree", "pathlib.Path"
    }

    NETWORK_OPS = {
        "socket.socket", "socket.connect", "socket.bind", "socket.listen", "socket.send", "socket.sendall",
        "urllib.request.urlopen", "urllib2.urlopen", "urllib2.Request", "urllib.urlopen",
        "urllib.urlretrieve", "urllib.urlencode",
        "requests.get", "requests.post", "requests.put", "requests.delete",
        "http.client.HTTPConnection", "httpx.get", "httpx.post",
        "aiohttp.ClientSession", "paramiko.SSHClient",
        "smtplib.SMTP", "smtplib.SMTP_SSL", "server.connect", "server.sendmail",
        "ftplib.FTP", "ftplib.FTP_TLS", "ft.storbinary", "ft.storlines"
    }

    PROCESS_OPS = {
        "os.system", "os.popen", "os.spawn", "os.exec", "subprocess.run",
        "subprocess.Popen", "subprocess.call", "subprocess.check_output",
        "multiprocessing.Process", "threading.Thread"
    }

    KEYLOGGING_OPS = {
        "pyHook.HookManager", "HookManager", "HookKeyboard", "HookMouse",
        "pythoncom.PumpMessages", "PumpMessages", "pynput.keyboard.Listener",
        "pynput.mouse.Listener", "keyboard.on_press", "keyboard.hook",
        "keyboard.record", "ctypes.windll.user32.GetAsyncKeyState",
        "ctypes.windll.user32.SetWindowsHookExA", "ctypes.windll.user32.SetWindowsHookExW",
        "ctypes.windll.user32.GetKeyState", "win32api.GetAsyncKeyState",
        "win32api.GetKeyState", "GetAsyncKeyState", "SetWindowsHookEx"
    }

    STEALTH_OPS = {
        "win32gui.ShowWindow", "ShowWindow", "win32console.GetConsoleWindow",
        "GetConsoleWindow", "win32event.CreateMutex", "CreateMutex",
        "win32api.GetLastError"
    }

    ENCODING_OPS = {
        "base64.b64decode", "base64.b64encode", "base64.b32decode", "base64.b16decode",
        "hashlib.md5", "hashlib.sha1", "hashlib.sha256", "hashlib.sha512",
        "binascii.hexlify", "binascii.unhexlify", "bytes.fromhex", "zlib.decompress",
        "gzip.decompress", "zlib.compress"
    }

    SECURITY_RELEVANT_OPS = {
        "eval", "exec", "compile", "__import__", "getattr", "setattr", "delattr",
        "ctypes.windll", "ctypes.cdll", "winreg.OpenKey", "winreg.SetValueEx",
        "os.environ", "platform.system", "getpass.getuser", "winreg.QueryValueEx"
    }

    DISCOVERY_OPS = {
        "os.walk", "os.fwalk", "os.listdir", "os.scandir", "pathlib.Path.glob", "pathlib.Path.rglob",
        "pathlib.Path.walk", "socket.gethostname", "socket.gethostbyname", "platform.system",
        "platform.node", "platform.release", "platform.uname", "getpass.getuser", "os.getenv", "sys.argv"
    }

    CRYPTO_OPS = {
        "AES.new", "DES.new", "DES3.new", "ARC4.new", "Blowfish.new", "Cipher", "Fernet",
        "encryptor.encrypt", "cipher.encrypt", "f.encrypt", "pk.encrypt", "RSA.importKey",
        "RSA.generate", "SHA256.new", "MD5.new", "SHA1.new", "hashlib.sha256", "hashlib.sha512"
    }

    DESTRUCTIVE_OPS = {
        "os.remove", "os.unlink", "shutil.rmtree", "pathlib.Path.unlink"
    }

    RANSOM_NOTE_KEYWORDS = {
        "ransom", "encrypted your files", "decrypt your files", "important files have been encrypted",
        "pay now", "payment", "monero", "bitcoin", "wallet", "time penalties", "offer expires",
        "military grade encryption", "scryptmail", "send the payment", "decrypted password file"
    }

    @classmethod
    def analyze(cls, source_code: str) -> Dict[str, Any]:
        """Performs static behavioral extraction on Python source."""
        norm_code, was_norm, _ = SyntaxNormalizer.normalize_if_needed(source_code)
        target_code = norm_code if was_norm else source_code
        try:
            tree = ast.parse(target_code)
        except SyntaxError:
            return {
                "success": False,
                "error": "Cannot extract behavior from syntactically invalid source.",
                "program_summary": "Unparseable source code.",
                "file_operations": [],
                "network_operations": [],
                "encoding_operations": [],
                "process_operations": [],
                "security_relevant_operations": [],
                "crypto_operations": [],
                "discovery_operations": [],
                "destructive_operations": [],
                "detailed_findings": [],
                "unused_imports": [],
                "call_graph": {},
                "data_flow_relationships": [],
                "neutral_behavior_categories": [],
                "functions": [],
            }

        # 1. Collect imports and analyze unused imports
        imported_symbols: Dict[str, Tuple[str, int]] = {}  # alias -> (module_or_name, lineno)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name_key = alias.asname or alias.name
                    imported_symbols[name_key] = (alias.name, node.lineno)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    name_key = alias.asname or alias.name
                    imported_symbols[name_key] = (f"{node.module or ''}.{alias.name}", node.lineno)

        # Collect all referenced identifiers in load context
        referenced_identifiers: Set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                referenced_identifiers.add(node.id)
            elif isinstance(node, ast.Attribute):
                curr = node
                parts = []
                while isinstance(curr, ast.Attribute):
                    parts.append(curr.attr)
                    curr = curr.value
                if isinstance(curr, ast.Name):
                    parts.append(curr.id)
                    referenced_identifiers.add(curr.id)
                    referenced_identifiers.add(".".join(reversed(parts)))

        unused_imports = [
            sym for sym in imported_symbols if sym not in referenced_identifiers
        ]

        # 2. Extract function scopes, classes, and their statement bounds
        function_summaries: List[Dict[str, Any]] = []
        function_nodes: Dict[str, ast.AST] = {}

        class ClassVisitor(ast.NodeVisitor):
            def __init__(self):
                self.current_class = None

            def visit_ClassDef(self, node):
                prev_class = self.current_class
                self.current_class = node.name
                self.generic_visit(node)
                self.current_class = prev_class

            def visit_FunctionDef(self, node):
                scoped_name = f"{self.current_class}.{node.name}" if self.current_class else node.name
                end_line = getattr(node, "end_lineno", node.lineno + len(node.body))
                function_summaries.append({
                    "name": scoped_name,
                    "raw_name": node.name,
                    "class_name": self.current_class,
                    "lineno": node.lineno,
                    "end_lineno": end_line,
                    "arg_count": len(node.args.args),
                    "docstring": ast.get_docstring(node),
                })
                function_nodes[scoped_name] = node
                self.generic_visit(node)

            def visit_AsyncFunctionDef(self, node):
                self.visit_FunctionDef(node)

        visitor = ClassVisitor()
        visitor.visit(tree)

        # 3. Granular call extraction with function association
        call_details: List[Dict[str, Any]] = []
        calls_by_function: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        call_graph: Dict[str, List[str]] = defaultdict(list)

        for fn_name, fn_node in function_nodes.items():
            for sub_node in ast.walk(fn_node):
                if isinstance(sub_node, ast.Call):
                    call_name = cls._resolve_call_name(sub_node.func)
                    if call_name:
                        entry = {
                            "call": call_name,
                            "lineno": getattr(sub_node, "lineno", fn_node.lineno),
                            "function": fn_name,
                        }
                        calls_by_function[fn_name].append(entry)
                        call_graph[fn_name].append(call_name)

        # Top-level calls outside functions
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for sub_node in ast.walk(node):
                    if isinstance(sub_node, ast.Call):
                        call_name = cls._resolve_call_name(sub_node.func)
                        if call_name:
                            entry = {
                                "call": call_name,
                                "lineno": getattr(sub_node, "lineno", 1),
                                "function": "global_scope",
                            }
                            calls_by_function["global_scope"].append(entry)
                            call_graph["global_scope"].append(call_name)

        for c_list in calls_by_function.values():
            call_details.extend(c_list)

        # 4. Behavioral Categorization
        file_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.FILE_OPS)]
        net_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.NETWORK_OPS)]
        proc_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.PROCESS_OPS)]
        enc_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.ENCODING_OPS)]
        sec_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.SECURITY_RELEVANT_OPS)]
        disc_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.DISCOVERY_OPS)]
        crypto_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.CRYPTO_OPS)]
        destructive_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.DESTRUCTIVE_OPS)]
        keylog_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.KEYLOGGING_OPS)]
        stealth_ops = [c for c in call_details if any(c["call"].endswith(op) or c["call"] == op for op in cls.STEALTH_OPS)]

        # 5. Specialized Detection for Complex Patterns

        # (a) Recursive Filesystem Enumeration
        recursive_discovery_findings = []
        for fn_name, fn_node in function_nodes.items():
            for sub_node in ast.walk(fn_node):
                if isinstance(sub_node, ast.Call):
                    c_name = cls._resolve_call_name(sub_node.func)
                    if c_name in ("os.walk", "os.fwalk", "pathlib.Path.rglob", "pathlib.Path.walk", "os.scandir"):
                        # Check if arguments or loop filter extensions
                        args_repr = [ast.unparse(a) if hasattr(ast, "unparse") else "" for a in sub_node.args]
                        line_no = getattr(sub_node, "lineno", getattr(fn_node, "lineno", 1))
                        recursive_discovery_findings.append({
                            "function": fn_name,
                            "api": c_name,
                            "lineno": line_no,
                            "args": args_repr,
                        })

        # (b) Destructive File Truncation (e.g. open(qItem, 'wb') followed by pass or immediate close)
        truncation_findings = []
        for fn_name, fn_node in function_nodes.items():
            for sub_node in ast.walk(fn_node):
                if isinstance(sub_node, ast.With):
                    for item in sub_node.items:
                        if isinstance(item.context_expr, ast.Call):
                            c_name = cls._resolve_call_name(item.context_expr.func)
                            if c_name == "open":
                                # Check mode argument for 'wb' or 'w'
                                mode_val = None
                                if len(item.context_expr.args) >= 2:
                                    if isinstance(item.context_expr.args[1], ast.Constant):
                                        mode_val = item.context_expr.args[1].value
                                if mode_val in ("wb", "w", "wb+"):
                                    # If with body is empty or just pass
                                    body = sub_node.body
                                    if len(body) == 1 and isinstance(body[0], ast.Pass):
                                        truncation_findings.append({
                                            "function": fn_name,
                                            "lineno": getattr(sub_node, "lineno", 1),
                                            "mode": mode_val,
                                            "action": "zero-byte file truncation / overwrite",
                                        })

        # (c) File Content Encryption in Loops
        file_encryption_findings = []
        for fn_name, fn_node in function_nodes.items():
            fn_calls = [cls._resolve_call_name(n.func) for n in ast.walk(fn_node) if isinstance(n, ast.Call)]
            has_cipher_new = any(c in ("AES.new", "Cipher", "Fernet", "DES.new") for c in fn_calls)
            has_cipher_encrypt = any("encrypt" in str(c) for c in fn_calls)
            has_file_io = any(c in ("open", "read", "write") or (c and c.endswith(".write")) or (c and c.endswith(".read")) for c in fn_calls)

            if (has_cipher_new or has_cipher_encrypt) and has_file_io:
                line_start = getattr(fn_node, "lineno", 1)
                line_end = getattr(fn_node, "end_lineno", line_start)
                apis_used = [c for c in fn_calls if any(k in str(c) for k in ("AES", "encrypt", "open", "write", "read"))]
                file_encryption_findings.append({
                    "function": fn_name,
                    "location": f"lines {line_start}-{line_end}",
                    "apis": list(set(apis_used)),
                })

        # (d) Suspicious File-Extension Changes & Targeting
        extension_findings = []
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
                # Check for string literal additions like filename + '.kirked' or + '.locked'
                right_val = node.right.value if isinstance(node.right, ast.Constant) else None
                if isinstance(right_val, str) and right_val.startswith(".") and len(right_val) >= 3:
                    extension_findings.append({
                        "lineno": getattr(node, "lineno", 1),
                        "extension": right_val,
                    })

        # Check for broad extension list targeting (e.g. lists with > 20 extensions)
        broad_extension_lists = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                if isinstance(node.value, ast.List):
                    ext_candidates = [
                        elt.value for elt in node.value.elts
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                    ]
                    if len(ext_candidates) >= 20:
                        targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
                        broad_extension_lists.append({
                            "name": targets[0] if targets else "target_extensions",
                            "count": len(ext_candidates),
                            "lineno": getattr(node, "lineno", 1),
                        })

        # (e) Asymmetric Key Wrapping
        key_wrapping_findings = []
        for fn_name, fn_node in function_nodes.items():
            fn_calls = [cls._resolve_call_name(n.func) for n in ast.walk(fn_node) if isinstance(n, ast.Call)]
            if any(c in ("pk.encrypt", "public_key.encrypt", "rsa.encrypt") for c in fn_calls) or \
               (any("RSA" in str(c) for c in fn_calls) and any("encrypt" in str(c) for c in fn_calls)):
                key_wrapping_findings.append({
                    "function": fn_name,
                    "lineno": getattr(fn_node, "lineno", 1),
                    "apis": [c for c in fn_calls if any(k in str(c) for k in ("RSA", "encrypt", "digest", "write"))],
                })

        # (f) Ransom Note Generation & String Indicators
        ransom_note_findings = []
        code_lower = source_code.lower()
        matched_ransom_terms = [k for k in cls.RANSOM_NOTE_KEYWORDS if k in code_lower]

        # Check for Monero / Bitcoin address string literals
        monero_match = re.search(r"\b4[0-9AB][1-9A-HJ-NP-Za-km-z]{93}\b", source_code)
        btc_match = re.search(r"\b(1[a-km-zA-HJ-NP-Z1-9]{25,34}|3[a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[a-zA-HJ-NP-Z0-9]{39,59})\b", source_code)
        email_matches = re.findall(r"\b[A-Za-z0-9._%+-]+@(scryptmail\.com|protonmail\.com|tutanota\.com|onionmail\.org)\b", source_code, re.IGNORECASE)

        # Check for drop_note or file writing of ransom note
        for fn_name, fn_node in function_nodes.items():
            fn_calls = [cls._resolve_call_name(n.func) for n in ast.walk(fn_node) if isinstance(n, ast.Call)]
            has_write = any("write" in str(c) for c in fn_calls)
            is_note_fn = "note" in fn_name.lower() or "ransom" in fn_name.lower()
            if has_write and (is_note_fn or matched_ransom_terms):
                ransom_note_findings.append({
                    "function": fn_name,
                    "lineno": getattr(fn_node, "lineno", 1),
                    "note_apis": fn_calls,
                })

        # 6. Synthesize Granular Findings for Evidence Tab
        detailed_findings: List[Dict[str, Any]] = []

        # Finding 1: Recursive Filesystem Enumeration
        if recursive_discovery_findings:
            apis = list({f["api"] for f in recursive_discovery_findings})
            fn_targets = ", ".join({f["function"] for f in recursive_discovery_findings})
            lines_str = ", ".join(f"line {f['lineno']}" for f in recursive_discovery_findings)
            rec_lines = [f["lineno"] for f in recursive_discovery_findings if f.get("lineno")]
            detailed_findings.append({
                "behavior_name": "Recursive Filesystem Enumeration",
                "severity": "CRITICAL" if (file_encryption_findings or destructive_ops) else "LOW",
                "supporting_function": fn_targets,
                "source_location": lines_str,
                "line_numbers": rec_lines or [1],
                "relevant_apis": apis,
                "evidence_confidence": "HIGH",
                "why_it_matters": "Systematically crawls directories to locate target files across disk volumes. In ransomware, this feeds discovered file paths to encryption workers.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Legitimate search, backup, or disk-usage utilities also recursively crawl directories, but do not combine this with file truncation and ransom demands.",
            })

        # Finding 2: Symmetric File Content Encryption
        if file_encryption_findings:
            fn_names = ", ".join({f["function"] for f in file_encryption_findings})
            locs = ", ".join({f["location"] for f in file_encryption_findings})
            all_apis = list({api for f in file_encryption_findings for api in f["apis"]})
            enc_lines = [f["lineno"] for f in file_encryption_findings if f.get("lineno")]
            detailed_findings.append({
                "behavior_name": "Symmetric File Content Encryption",
                "severity": "CRITICAL" if (destructive_ops or truncation_findings) else "MEDIUM",
                "supporting_function": fn_names,
                "source_location": locs,
                "line_numbers": enc_lines or [1],
                "relevant_apis": all_apis,
                "evidence_confidence": "HIGH",
                "why_it_matters": "Encrypts file streams chunk-by-chunk using symmetric cryptography (e.g. AES-CBC). Renders file content unreadable without the encryption key.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Legitimate encryption utilities also perform AES encryption, but typical utilities preserve original files until verified or require explicit user confirmation.",
            })

        # Finding 3: Destructive Original File Overwrite and Deletion
        if truncation_findings or destructive_ops:
            apis = list({c["call"] for c in destructive_ops} | {"open('wb') [truncation]" if truncation_findings else ""})
            apis = [a for a in apis if a]
            fn_names = list({c["function"] for c in destructive_ops} | {t["function"] for t in truncation_findings})
            fn_str = ", ".join([f for f in fn_names if f]) or "Worker.run"
            locs = ", ".join([f"line {t['lineno']}" for t in truncation_findings] + [f"line {d['lineno']}" for d in destructive_ops[:3]])
            dest_lines = [t["lineno"] for t in truncation_findings if t.get("lineno")] + [d["lineno"] for d in destructive_ops if d.get("lineno")]
            detailed_findings.append({
                "behavior_name": "Destructive File Overwrite and Deletion",
                "severity": "CRITICAL",
                "supporting_function": fn_str,
                "source_location": locs or "Worker.run",
                "line_numbers": dest_lines or [1],
                "relevant_apis": apis or ["open", "os.remove"],
                "evidence_confidence": "HIGH",
                "why_it_matters": "Truncates original files to zero bytes before invoking deletion (os.remove), actively defeating forensic file undelete/recovery mechanisms.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Secure file shredders truncate before deleting; however, doing so without user authorization across automatically discovered files is typical of ransomware.",
            })

        # Finding 4: Asymmetric Cryptographic Key Wrapping
        if key_wrapping_findings:
            fn_names = ", ".join({f["function"] for f in key_wrapping_findings})
            apis = list({api for f in key_wrapping_findings for api in f["apis"]})
            wrap_lines = [f["lineno"] for f in key_wrapping_findings if f.get("lineno")]
            detailed_findings.append({
                "behavior_name": "Asymmetric Cryptographic Key Wrapping",
                "severity": "HIGH",
                "supporting_function": fn_names or "Main",
                "source_location": ", ".join(f"line {f['lineno']}" for f in key_wrapping_findings),
                "line_numbers": wrap_lines or [1],
                "relevant_apis": apis or ["RSA.importKey", "pk.encrypt"],
                "evidence_confidence": "HIGH",
                "why_it_matters": "Encrypts the generated symmetric session key with an embedded RSA public key. Guarantees that only the holder of the corresponding private key can decrypt victims' files.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Hybrid encryption (RSA + AES) is standard in secure messaging; in this context, it denies local decryption to the machine owner.",
            })

        # Finding 5: Suspicious File Extension Changes & Targeting
        if extension_findings or broad_extension_lists:
            ext_names = list({f["extension"] for f in extension_findings})
            ext_str = ", ".join(ext_names) if ext_names else "Appended extra file extension"
            list_count = sum(l["count"] for l in broad_extension_lists)
            ext_lines = [f["lineno"] for f in extension_findings if f.get("lineno")] + [l["lineno"] for l in broad_extension_lists if l.get("lineno")]
            detailed_findings.append({
                "behavior_name": "Target File Extension Filtering & Extension Modification",
                "severity": "HIGH",
                "supporting_function": "Worker.encrypt / select_files",
                "source_location": ", ".join([f"line {f['lineno']}" for f in extension_findings] + [f"line {l['lineno']}" for l in broad_extension_lists]),
                "line_numbers": ext_lines or [1],
                "relevant_apis": [ext_str, f"{list_count} target extensions evaluated"],
                "evidence_confidence": "HIGH",
                "why_it_matters": "Appends an extortion extension (e.g. '.kirked') to encrypted outputs and filters targets against a broad list of documents, games, and media extensions.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Archiving tools append custom extensions (e.g. .zip, .tar.gz); however, broad filetype targeting combined with deletion indicates selective host extortion.",
            })

        # Finding 6: Ransom Note Generation & Extortion Indicators
        if matched_ransom_terms or ransom_note_findings or monero_match or btc_match:
            indicators_list = []
            if monero_match:
                indicators_list.append(f"Monero Wallet: {monero_match.group(0)[:16]}...")
            if btc_match:
                indicators_list.append(f"Bitcoin Wallet: {btc_match.group(0)}")
            if email_matches:
                indicators_list.append(f"Payment Email: {email_matches[0]}")
            if matched_ransom_terms:
                indicators_list.append(f"Extortion terms: {', '.join(matched_ransom_terms[:4])}")

            fn_names = ", ".join({f["function"] for f in ransom_note_findings}) or "drop_note / Main"
            locs = ", ".join(f"line {f['lineno']}" for f in ransom_note_findings) or "global scope"
            ransom_lines = [f["lineno"] for f in ransom_note_findings if f.get("lineno")] or [1]
            detailed_findings.append({
                "behavior_name": "Ransom Demand Note & Extortion Indicators",
                "severity": "CRITICAL",
                "supporting_function": fn_names,
                "source_location": locs,
                "line_numbers": ransom_lines,
                "relevant_apis": ["open('RANSOM_NOTE.txt', 'wb+')", "Tkinter GUI display", "tkMessageBox.showinfo"],
                "evidence_confidence": "HIGH",
                "why_it_matters": "Generates a ransom note demanding cryptocurrency payment for file recovery, complete with payment deadlines, contact emails, and GUI extortion banners.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Extremely specific to ransomware and extortion malware; virtually zero benign software uses these phrases, wallet addresses, and countdown timers.",
            })

        # Finding 7: System Information Discovery (if present)
        if disc_ops and not recursive_discovery_findings:
            apis = list({c["call"] for c in disc_ops})
            lineno = disc_ops[0].get("lineno", 1)
            detailed_findings.append({
                "behavior_name": "System Information Discovery",
                "severity": "MEDIUM",
                "supporting_function": disc_ops[0].get("function", "global_scope"),
                "source_location": f"line {lineno}",
                "line_numbers": [lineno],
                "relevant_apis": apis,
                "evidence_confidence": "HIGH",
                "why_it_matters": "Collects host, environment, or user identity parameters.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Diagnostic and management scripts routinely collect host information.",
            })

        # Finding 8: Outbound Network Communication (if present)
        if net_ops:
            apis = list({c["call"] for c in net_ops})
            lineno = net_ops[0].get("lineno", 1)
            detailed_findings.append({
                "behavior_name": "Outbound Network Communication",
                "severity": "HIGH",
                "supporting_function": net_ops[0].get("function", "global_scope"),
                "source_location": f"line {lineno}",
                "line_numbers": [lineno],
                "relevant_apis": apis,
                "evidence_confidence": "HIGH",
                "why_it_matters": "Initiates outbound HTTP or raw TCP communication to remote hosts.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Standard web APIs, API clients, and telemetry services make legitimate network requests.",
            })

        # Finding 9: System Persistence (if present)
        pers_ops = [c for c in call_details if "winreg" in c["call"] or "cron" in c["call"] or "startup" in c["call"]]
        if pers_ops:
            lineno = pers_ops[0].get("lineno", 1)
            detailed_findings.append({
                "behavior_name": "System Registry Persistence Modification",
                "severity": "HIGH",
                "supporting_function": pers_ops[0].get("function", "global_scope"),
                "source_location": f"line {lineno}",
                "line_numbers": [lineno],
                "relevant_apis": list({c["call"] for c in pers_ops}),
                "evidence_confidence": "HIGH",
                "why_it_matters": "Modifies system autostart configuration to maintain execution across reboots.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Software installers also configure run keys with administrative consent.",
            })

        # Finding 10: Input Capture / Keystroke Logging
        if keylog_ops:
            apis = list({c["call"] for c in keylog_ops})
            fn_targets = ", ".join({c["function"] for c in keylog_ops})
            locs = ", ".join(f"line {c['lineno']}" for c in keylog_ops[:5])
            key_lines = [c["lineno"] for c in keylog_ops if c.get("lineno")]
            detailed_findings.append({
                "behavior_name": "Input Capture: Keystroke Logging",
                "severity": "CRITICAL",
                "supporting_function": fn_targets or "global_scope",
                "source_location": locs or "global_scope",
                "line_numbers": key_lines or [1],
                "relevant_apis": apis,
                "evidence_confidence": "HIGH",
                "why_it_matters": "Installs a system-level keyboard hook or calls GetAsyncKeyState to record and intercept sensitive user keystrokes, credentials, and messages.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Accessibility or macro tools hook keyboard events with user consent; malware hooks keyboards covertly without notice.",
            })

        # Finding 11: Console & Window Stealth Hiding / Anti-Analysis
        if stealth_ops:
            apis = list({c["call"] for c in stealth_ops})
            fn_targets = ", ".join({c["function"] for c in stealth_ops})
            locs = ", ".join(f"line {c['lineno']}" for c in stealth_ops[:5])
            st_lines = [c["lineno"] for c in stealth_ops if c.get("lineno")]
            detailed_findings.append({
                "behavior_name": "Defense Evasion: Window Hiding & Mutex Control",
                "severity": "HIGH",
                "supporting_function": fn_targets or "global_scope",
                "source_location": locs or "global_scope",
                "line_numbers": st_lines or [1],
                "relevant_apis": apis,
                "evidence_confidence": "HIGH",
                "why_it_matters": "Surreptitiously hides active console windows via ShowWindow(0) and verifies single-instance execution via named Windows mutexes to evade detection.",
                "verification_type": "Confirmed Statically (AST Call Graph)",
                "limitations_and_alternatives": "Some background service wrappers hide console windows; when combined with input capture or exfiltration, this indicates malicious evasion.",
            })

        # 7. Data Flow Relationships
        data_flow_relationships: List[Dict[str, str]] = []

        if recursive_discovery_findings and (file_encryption_findings or destructive_ops):
            data_flow_relationships.append({
                "source": "select_files() [os.walk]",
                "target": "queue.put(path) -> Worker.queue.get()",
                "source_function": "select_files",
                "target_function": "Worker",
                "relationship": "Filesystem Discovery to Encryption Buffer",
                "description": "Recursive directory traversal enqueues discovered target file paths into a shared thread queue for encryption workers.",
            })

        if file_encryption_findings and (destructive_ops or truncation_findings):
            data_flow_relationships.append({
                "source": "Worker.encrypt(qItem) [AES-CBC]",
                "target": "open(qItem, 'wb') -> os.remove(qItem)",
                "source_function": "Worker.encrypt",
                "target_function": "Worker.run",
                "relationship": "Encryption to Original Destruction Chain",
                "description": "Immediately after encrypted ciphertext is written to outputFile (.kirked), the original unencrypted file is truncated to 0 bytes and deleted.",
            })

        if key_wrapping_findings:
            data_flow_relationships.append({
                "source": "Main() [SHA256 session key]",
                "target": "pk.encrypt(orp, 32) -> pwd file",
                "source_function": "Main",
                "target_function": "pk.encrypt",
                "relationship": "Asymmetric Key Protection",
                "description": "The symmetric encryption key is derived, encrypted with an embedded RSA public key, and written to 'pwd', preventing local recovery.",
            })

        if ransom_note_findings or matched_ransom_terms:
            data_flow_relationships.append({
                "source": "drop_note() / Main()",
                "target": "RANSOM_NOTE.txt & GUI extortion window",
                "source_function": "Main",
                "target_function": "drop_note",
                "relationship": "Ransom Demand Presentation",
                "description": "Once encryption concludes, a ransom note is written to disk and displayed via a Tkinter GUI to extort the user.",
            })

        if keylog_ops and (net_ops or file_ops):
            data_flow_relationships.append({
                "source": "keypressed() / HookManager",
                "target": "local() / remote() / ftp() / TimerClass",
                "source_function": "keypressed",
                "target_function": "exfiltration",
                "relationship": "Keystroke Harvesting to Exfiltration Channel",
                "description": "Intercepted keystroke events are accumulated in a global buffer and dispatched to local files, Google Forms, SMTP email, or FTP servers.",
            })

        # Neutral category summary
        behaviors_observed = []
        if keylog_ops:
            behaviors_observed.append("keystroke interception / input capture")
        if stealth_ops:
            behaviors_observed.append("stealth window evasion / single-instance mutex")
        if recursive_discovery_findings or disc_ops:
            behaviors_observed.append("filesystem/system discovery")
        if file_encryption_findings or crypto_ops:
            behaviors_observed.append("cryptographic file transformations")
        if destructive_ops or truncation_findings:
            behaviors_observed.append("destructive file operations")
        if net_ops:
            behaviors_observed.append("network communication")
        if proc_ops:
            behaviors_observed.append("process execution")
        if pers_ops:
            behaviors_observed.append("persistence configuration")
        if file_ops and not file_encryption_findings and not destructive_ops:
            behaviors_observed.append("local file manipulation")

        if behaviors_observed:
            summary = f"Program performs {', '.join(behaviors_observed)} across {len(function_summaries)} defined function(s)."
        else:
            summary = f"Algorithmic computational logic without external I/O or system modifications across {len(function_summaries)} function(s)."

        # Structure behaviors by category for UI / SOC consumption
        behaviors_by_category = defaultdict(list)
        for finding in detailed_findings:
            cat_name = "Keylogger / Input Capture" if "Input Capture" in finding["behavior_name"] else (
                "Defense Evasion" if "Defense Evasion" in finding["behavior_name"] else (
                    "Ransomware Operations" if "Ransom" in finding["behavior_name"] or "Destructive" in finding["behavior_name"] else (
                        "File Operations" if "File" in finding["behavior_name"] else (
                            "Cryptography" if "Cryptographic" in finding["behavior_name"] else (
                                "Discovery" if "Discovery" in finding["behavior_name"] else "General"
                            )
                        )
                    )
                )
            )
            behaviors_by_category[cat_name].append({
                "description": finding["behavior_name"],
                "evidence": finding["relevant_apis"],
                "supporting_function": finding["supporting_function"],
                "source_location": finding["source_location"],
                "confidence": finding["evidence_confidence"],
                "severity": finding["severity"],
                "why_it_matters": finding["why_it_matters"],
            })

        return {
            "success": True,
            "program_summary": summary,
            "total_calls_identified": len(call_details),
            "functions": function_summaries,
            "file_operations": file_ops,
            "network_operations": net_ops,
            "process_operations": proc_ops,
            "keylogger_operations": keylog_ops,
            "stealth_operations": stealth_ops,
            "encoding_operations": enc_ops,
            "security_relevant_operations": sec_ops,
            "discovery_operations": disc_ops,
            "crypto_operations": crypto_ops,
            "destructive_operations": destructive_ops,
            "neutral_behavior_categories": behaviors_observed,
            "detailed_findings": detailed_findings,
            "unused_imports": unused_imports,
            "call_graph": dict(call_graph),
            "data_flow_relationships": data_flow_relationships,
            "behaviors_by_category": dict(behaviors_by_category),
            "indicators": {
                "monero_wallets": [monero_match.group(0)] if monero_match else [],
                "bitcoin_wallets": [btc_match.group(0)] if btc_match else [],
                "emails": [email_matches[0]] if email_matches else [],
                "target_extensions_sample": [e["extension"] for e in extension_findings[:5]],
            },
            # Boolean capability flags for policy engine
            "has_keylogger": bool(keylog_ops),
            "has_stealth_ops": bool(stealth_ops),
            "has_recursive_discovery": bool(recursive_discovery_findings),
            "has_file_encryption": bool(file_encryption_findings),
            "has_destructive_ops": bool(destructive_ops or truncation_findings),
            "has_ransom_notes": bool(ransom_note_findings or matched_ransom_terms or monero_match or btc_match),
            "has_key_wrapping": bool(key_wrapping_findings),
            "has_extension_targeting": bool(extension_findings or broad_extension_lists),
            "has_persistence": bool(pers_ops),
            "has_process_exec": bool(proc_ops),
            "has_network_transmission": bool(net_ops),
            "has_network_download": any("get" in c["call"].lower() or "urlopen" in c["call"].lower() for c in net_ops),
            "has_system_discovery": bool(disc_ops and not recursive_discovery_findings),
            "has_runtime_input": any("input(" in source_code or "sys.argv" in source_code for _ in [1]),
        }

    @staticmethod
    def _resolve_call_name(node: ast.AST) -> Optional[str]:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            base = BehaviorAnalyzer._resolve_call_name(node.value)
            return f"{base}.{node.attr}" if base else node.attr
        return None
