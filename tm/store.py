"""
tm/store.py
-----------
SQLite Translation Memory keyed on ``(source_hash, target_lang, glossary_version, engine)``.
Tracks entry lifecycle status: ``machine``, ``reviewed``, ``stale``, or ``failed_qa``.
"""

import hashlib
import json
import os
import sqlite3
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set

TM_STATUSES = ("machine", "reviewed", "stale", "failed_qa")
DEFAULT_TM_PATH = ".synapse_tm.sqlite"


def compute_source_hash(text: str) -> str:
    """Returns a deterministic SHA-256 hex digest for source text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compute_glossary_version(glossary: Optional[Dict[str, str]]) -> str:
    """Returns a deterministic short hash representing the exact glossary state."""
    if not glossary:
        return "none"
    canonical = json.dumps(sorted(glossary.items()), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class TMEntry:
    """A single Translation Memory row."""

    source_hash: str
    target_lang: str
    glossary_version: str
    engine: str
    source_text: str
    target_text: str
    status: str
    key_name: Optional[str]
    qa_score: Optional[int]
    updated_at: float


class TranslationMemory:
    """Thread-safe local SQLite store for translation reuse and review protection."""

    def __init__(self, db_path: str = DEFAULT_TM_PATH) -> None:
        self.db_path = db_path
        parent = os.path.dirname(db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS translations (
                    source_hash TEXT NOT NULL,
                    target_lang TEXT NOT NULL,
                    glossary_version TEXT NOT NULL,
                    engine TEXT NOT NULL,
                    source_text TEXT NOT NULL,
                    target_text TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'machine'
                        CHECK (status IN ('machine', 'reviewed', 'stale', 'failed_qa')),
                    key_name TEXT,
                    qa_score INTEGER,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (source_hash, target_lang, glossary_version, engine)
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tm_key_lang ON translations (key_name, target_lang)"
            )

    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> TMEntry:
        return TMEntry(
            source_hash=row["source_hash"],
            target_lang=row["target_lang"],
            glossary_version=row["glossary_version"],
            engine=row["engine"],
            source_text=row["source_text"],
            target_text=row["target_text"],
            status=row["status"],
            key_name=row["key_name"],
            qa_score=row["qa_score"],
            updated_at=row["updated_at"],
        )

    def get(
        self,
        source_text: str,
        target_lang: str,
        glossary_version: str = "none",
        engine: str = "argos",
    ) -> Optional[TMEntry]:
        """Fetches an exact TM entry by composite primary key."""
        src_hash = compute_source_hash(source_text)
        row = self._conn.execute(
            """
            SELECT * FROM translations
            WHERE source_hash = ? AND target_lang = ? AND glossary_version = ? AND engine = ?
            """,
            (src_hash, target_lang, glossary_version, engine),
        ).fetchone()
        return self._row_to_entry(row) if row else None

    def get_reviewed_for_key(self, key_name: str, target_lang: str) -> Optional[TMEntry]:
        """Returns a reviewed entry for ``key_name`` + ``target_lang`` if one exists."""
        row = self._conn.execute(
            """
            SELECT * FROM translations
            WHERE key_name = ? AND target_lang = ? AND status = 'reviewed'
            ORDER BY updated_at DESC LIMIT 1
            """,
            (key_name, target_lang),
        ).fetchone()
        return self._row_to_entry(row) if row else None

    def put(
        self,
        source_text: str,
        target_lang: str,
        target_text: str,
        *,
        glossary_version: str = "none",
        engine: str = "argos",
        status: str = "machine",
        key_name: Optional[str] = None,
        qa_score: Optional[int] = None,
        force_overwrite_reviewed: bool = False,
    ) -> TMEntry:
        """Inserts or updates a TM row. Never overwrites a ``reviewed`` entry unless forced."""
        if status not in TM_STATUSES:
            raise ValueError(f"Invalid TM status: {status!r}. Expected one of {TM_STATUSES}.")
        src_hash = compute_source_hash(source_text)
        now = time.time()

        existing = self._conn.execute(
            """
            SELECT status FROM translations
            WHERE source_hash = ? AND target_lang = ? AND glossary_version = ? AND engine = ?
            """,
            (src_hash, target_lang, glossary_version, engine),
        ).fetchone()

        if existing and existing["status"] == "reviewed" and not force_overwrite_reviewed:
            entry = self.get(source_text, target_lang, glossary_version, engine)
            assert entry is not None
            return entry

        with self._conn:
            self._conn.execute(
                """
                INSERT INTO translations (
                    source_hash, target_lang, glossary_version, engine,
                    source_text, target_text, status, key_name, qa_score, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_hash, target_lang, glossary_version, engine)
                DO UPDATE SET
                    target_text = excluded.target_text,
                    status = excluded.status,
                    key_name = COALESCE(excluded.key_name, translations.key_name),
                    qa_score = excluded.qa_score,
                    updated_at = excluded.updated_at
                """,
                (
                    src_hash,
                    target_lang,
                    glossary_version,
                    engine,
                    source_text,
                    target_text,
                    status,
                    key_name,
                    qa_score,
                    now,
                ),
            )
        entry = self.get(source_text, target_lang, glossary_version, engine)
        assert entry is not None
        return entry

    def mark_reviewed(
        self,
        source_text: str,
        target_lang: str,
        target_text: Optional[str] = None,
        *,
        glossary_version: str = "none",
        engine: str = "argos",
        key_name: Optional[str] = None,
    ) -> Optional[TMEntry]:
        """Promotes an entry to ``reviewed`` status (optionally updating target_text)."""
        existing = self.get(source_text, target_lang, glossary_version, engine)
        if existing is None and target_text is None:
            return None
        new_target = target_text if target_text is not None else existing.target_text  # type: ignore[union-attr]
        return self.put(
            source_text,
            target_lang,
            new_target,
            glossary_version=glossary_version,
            engine=engine,
            status="reviewed",
            key_name=key_name or (existing.key_name if existing else None),
            qa_score=existing.qa_score if existing else 100,
            force_overwrite_reviewed=True,
        )

    def mark_stale_for_missing_keys(self, active_keys: Set[str], target_lang: str) -> int:
        """Marks rows for ``target_lang`` whose ``key_name`` is no longer in ``active_keys`` as stale."""
        rows = self._conn.execute(
            """
            SELECT source_hash, glossary_version, engine, key_name, status
            FROM translations
            WHERE target_lang = ? AND key_name IS NOT NULL AND status != 'stale'
            """,
            (target_lang,),
        ).fetchall()
        updated = 0
        now = time.time()
        with self._conn:
            for row in rows:
                if row["key_name"] not in active_keys:
                    self._conn.execute(
                        """
                        UPDATE translations
                        SET status = 'stale', updated_at = ?
                        WHERE source_hash = ? AND target_lang = ? AND glossary_version = ? AND engine = ?
                        """,
                        (now, row["source_hash"], target_lang, row["glossary_version"], row["engine"]),
                    )
                    updated += 1
        return updated

    def list_entries(
        self,
        *,
        target_lang: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 200,
    ) -> List[TMEntry]:
        """Lists TM entries filtered optionally by target language and/or status."""
        clauses: List[str] = []
        params: List[Any] = []
        if target_lang:
            clauses.append("target_lang = ?")
            params.append(target_lang)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        rows = self._conn.execute(
            f"SELECT * FROM translations {where} ORDER BY updated_at DESC LIMIT ?",
            params,
        ).fetchall()
        return [self._row_to_entry(r) for r in rows]

    def stats(self) -> Dict[str, Any]:
        """Returns aggregate counts grouped by status and target language."""
        by_status = {s: 0 for s in TM_STATUSES}
        for row in self._conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM translations GROUP BY status"
        ).fetchall():
            by_status[row["status"]] = int(row["cnt"])
        by_lang = {
            row["target_lang"]: int(row["cnt"])
            for row in self._conn.execute(
                "SELECT target_lang, COUNT(*) AS cnt FROM translations GROUP BY target_lang"
            ).fetchall()
        }
        return {"total": sum(by_status.values()), "by_status": by_status, "by_lang": by_lang}

    def close(self) -> None:
        """Closes the underlying SQLite connection."""
        self._conn.close()
