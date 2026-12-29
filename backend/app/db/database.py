"""
SQLite Persistence Layer for DISSECT.
Stores scan roots, exclusions, discovered files, investigation history, and LLM explanations.
Thread-safe connection handling with automatic table schema creation.
"""

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger

logger = get_logger("dissect_db")


class DatabaseManager:
    _instance: Optional["DatabaseManager"] = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DatabaseManager, cls).__new__(cls)
                cls._instance._db_path = settings.BASE_DIR / "dissect.db"
                cls._instance._local = threading.local()
                cls._instance._init_db()
        return cls._instance

    def _get_connection(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            conn = sqlite3.connect(str(self._db_path), timeout=30.0)
            conn.row_factory = sqlite3.Row
            # Enable WAL mode for concurrent readers and fast writes
            conn.execute("PRAGMA journal_mode=WAL;")
            self._local.conn = conn
        return self._local.conn

    def _init_db(self):
        """Initializes database schema if tables do not already exist."""
        conn = sqlite3.connect(str(self._db_path), timeout=30.0)
        cursor = conn.cursor()

        # 1. Configured Scan Roots
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scan_roots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                canonical_path TEXT UNIQUE NOT NULL,
                added_at REAL NOT NULL,
                last_scanned REAL
            );
        """)

        # 2. Configured Custom Exclusions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scan_exclusions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern TEXT UNIQUE NOT NULL,
                added_at REAL NOT NULL
            );
        """)

        # 3. Discovered Files Inventory
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS discovered_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                canonical_path TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                extension TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                mtime REAL NOT NULL,
                sha256 TEXT,
                file_format TEXT,
                triage_status TEXT,
                obfuscation_status TEXT,
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL,
                last_analyzed REAL,
                analysis_id TEXT
            );
        """)

        # 4. Investigations / Analysis Records
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS investigations (
                analysis_id TEXT PRIMARY KEY,
                task_id TEXT,
                filename TEXT NOT NULL,
                created_at REAL NOT NULL,
                source_hash TEXT NOT NULL,
                evaluation_mode TEXT,
                confidence_pct INTEGER,
                confidence_verdict TEXT,
                threat_classification TEXT,
                obfuscation_score REAL,
                detected_patterns_count INTEGER,
                lines_count INTEGER,
                code_snippet TEXT,
                full_result_json TEXT NOT NULL
            );
        """)

        # 5. LLM Explanations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS llm_explanations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id TEXT NOT NULL,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                status TEXT NOT NULL,
                explanation_json TEXT,
                error_message TEXT,
                created_at REAL NOT NULL,
                FOREIGN KEY (analysis_id) REFERENCES investigations (analysis_id)
            );
        """)

        conn.commit()
        conn.close()
        logger.info(f"Initialized DISSECT SQLite database at: {self._db_path}")

    # ==================== Roots & Exclusions ====================

    def save_scan_root(self, canonical_path: str):
        conn = self._get_connection()
        with conn:
            conn.execute(
                "INSERT OR REPLACE INTO scan_roots (canonical_path, added_at) VALUES (?, ?);",
                (canonical_path, time.time())
            )

    def remove_scan_root(self, canonical_path: str):
        conn = self._get_connection()
        with conn:
            conn.execute("DELETE FROM scan_roots WHERE canonical_path = ?;", (canonical_path,))

    def get_all_scan_roots(self) -> List[str]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT canonical_path FROM scan_roots ORDER BY canonical_path ASC;")
        return [row["canonical_path"] for row in cursor.fetchall()]

    def save_exclusion(self, pattern: str):
        conn = self._get_connection()
        with conn:
            conn.execute(
                "INSERT OR REPLACE INTO scan_exclusions (pattern, added_at) VALUES (?, ?);",
                (pattern, time.time())
            )

    def remove_exclusion(self, pattern: str):
        conn = self._get_connection()
        with conn:
            conn.execute("DELETE FROM scan_exclusions WHERE pattern = ?;", (pattern,))

    def get_all_exclusions(self) -> List[str]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT pattern FROM scan_exclusions ORDER BY pattern ASC;")
        return [row["pattern"] for row in cursor.fetchall()]

    # ==================== Discovered Files ====================

    def upsert_discovered_file(
        self,
        canonical_path: str,
        filename: str,
        extension: str,
        file_size: int,
        mtime: float,
        sha256: Optional[str] = None,
        file_format: Optional[str] = None,
        triage_status: Optional[str] = None,
        obfuscation_status: Optional[str] = None,
        analysis_id: Optional[str] = None,
    ):
        conn = self._get_connection()
        now = time.time()
        with conn:
            conn.execute("""
                INSERT INTO discovered_files (
                    canonical_path, filename, extension, file_size, mtime, sha256,
                    file_format, triage_status, obfuscation_status, first_seen, last_seen, analysis_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(canonical_path) DO UPDATE SET
                    filename=excluded.filename,
                    extension=excluded.extension,
                    file_size=excluded.file_size,
                    mtime=excluded.mtime,
                    sha256=COALESCE(excluded.sha256, discovered_files.sha256),
                    file_format=COALESCE(excluded.file_format, discovered_files.file_format),
                    triage_status=COALESCE(excluded.triage_status, discovered_files.triage_status),
                    obfuscation_status=COALESCE(excluded.obfuscation_status, discovered_files.obfuscation_status),
                    last_seen=excluded.last_seen,
                    analysis_id=COALESCE(excluded.analysis_id, discovered_files.analysis_id);
            """, (
                canonical_path, filename, extension, file_size, mtime, sha256,
                file_format, triage_status, obfuscation_status, now, now, analysis_id
            ))

    def get_discovered_files(self, limit: int = 100) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT canonical_path, filename, extension, file_size, mtime, sha256,
                   file_format, triage_status, obfuscation_status, first_seen, last_seen, analysis_id
            FROM discovered_files
            ORDER BY last_seen DESC
            LIMIT ?;
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]

    def delete_discovered_file(self, canonical_path: str):
        conn = self._get_connection()
        with conn:
            conn.execute("DELETE FROM discovered_files WHERE canonical_path = ?;", (canonical_path,))

    # ==================== Investigations ====================

    def save_investigation(self, result: Dict[str, Any], task_id: str):
        aid = result.get("analysis_id")
        if not aid:
            return
        conf_info = result.get("confidence_info", {})
        obf_info = result.get("obfuscation_info", {})
        threat_info = result.get("threat_assessment", {}) or result.get("classification", {})
        code = result.get("input_code") or ""

        conn = self._get_connection()
        with conn:
            conn.execute("""
                INSERT OR REPLACE INTO investigations (
                    analysis_id, task_id, filename, created_at, source_hash,
                    evaluation_mode, confidence_pct, confidence_verdict, threat_classification,
                    obfuscation_score, detected_patterns_count, lines_count, code_snippet, full_result_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                aid,
                task_id,
                result.get("filename", "unknown.py"),
                result.get("created_at", time.time()),
                result.get("source_hash", ""),
                result.get("evaluation_mode", "Blind Mode"),
                conf_info.get("confidence_percentage", 0),
                conf_info.get("confidence_verdict", "Medium"),
                threat_info.get("classification", "LIKELY BENIGN"),
                obf_info.get("overall_obfuscation_score", 0.0),
                obf_info.get("detected_patterns_count", 0),
                len(code.splitlines()),
                code[:200],
                json.dumps(result),
            ))

    def get_investigation(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT full_result_json FROM investigations WHERE analysis_id = ?;", (analysis_id,))
        row = cursor.fetchone()
        if row and row["full_result_json"]:
            return json.loads(row["full_result_json"])
        return None

    def get_all_investigations(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT analysis_id, task_id, filename, created_at, source_hash,
                   evaluation_mode, confidence_pct, confidence_verdict, threat_classification,
                   obfuscation_score, detected_patterns_count, lines_count, code_snippet
            FROM investigations
            ORDER BY created_at DESC
            LIMIT ?;
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]

    # ==================== LLM Explanations ====================

    def save_llm_explanation(
        self,
        analysis_id: str,
        provider: str,
        model: str,
        status: str,
        explanation_json: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None
    ):
        conn = self._get_connection()
        with conn:
            conn.execute("""
                INSERT INTO llm_explanations (
                    analysis_id, provider, model, status, explanation_json, error_message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (
                analysis_id,
                provider,
                model,
                status,
                json.dumps(explanation_json) if explanation_json else None,
                error_message,
                time.time()
            ))

    def get_llm_explanation(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT provider, model, status, explanation_json, error_message, created_at
            FROM llm_explanations
            WHERE analysis_id = ?
            ORDER BY created_at DESC LIMIT 1;
        """, (analysis_id,))
        row = cursor.fetchone()
        if row:
            res = dict(row)
            if res.get("explanation_json"):
                res["explanation"] = json.loads(res["explanation_json"])
            return res
        return None


# Global singleton database instance
db = DatabaseManager()
