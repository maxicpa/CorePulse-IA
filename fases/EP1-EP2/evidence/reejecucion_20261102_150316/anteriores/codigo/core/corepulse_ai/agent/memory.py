\
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..sanitization import sanitize_context


MAX_SHORT_TERM_EVENTS = 12
MAX_MEMORY_CHARS = 1800


def _tokens(text: str) -> set[str]:
    return {token.casefold() for token in text.replace("_", " ").split() if len(token) >= 3}


@dataclass
class MemoryRecord:
    memory_id: int
    session_id: str
    kind: str
    content: str
    metadata: dict[str, Any]
    created_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "session_id": self.session_id,
            "kind": self.kind,
            "content": self.content,
            "metadata": self.metadata,
            "created_at_utc": self.created_at_utc,
        }


class ShortTermMemory:
    """Memoria de trabajo por sesión, acotada y no persistente."""

    def __init__(self, max_events: int = MAX_SHORT_TERM_EVENTS):
        self.max_events = max_events
        self._sessions: dict[str, list[dict[str, str]]] = {}

    def append(self, session_id: str, role: str, content: str) -> None:
        clean = sanitize_context(str(content), MAX_MEMORY_CHARS)
        if not clean:
            return
        events = self._sessions.setdefault(session_id, [])
        events.append({"role": role, "content": clean})
        del events[:-self.max_events]

    def get(self, session_id: str, limit: int = 6) -> list[dict[str, str]]:
        return [dict(item) for item in self._sessions.get(session_id, [])[-limit:]]

    def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)


class LongTermMemory:
    """Memoria persistente SQLite para continuidad entre ejecuciones.

    Guarda resúmenes sanitizados y metadatos de decisión. No persiste API keys
    ni blobs completos de telemetría.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        return con

    def _init_db(self) -> None:
        with self._connect() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                )
                """
            )
            con.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_session ON memories(session_id, id DESC)"
            )

    def add(
        self,
        session_id: str,
        kind: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        clean = sanitize_context(str(content), MAX_MEMORY_CHARS)
        safe_metadata = dict(metadata or {})
        safe_metadata.pop("api_key", None)
        safe_metadata.pop("GROQ_API_KEY", None)
        created = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            cur = con.execute(
                """
                INSERT INTO memories(session_id, kind, content, metadata_json, created_at_utc)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    str(kind),
                    clean,
                    json.dumps(safe_metadata, ensure_ascii=False, sort_keys=True),
                    created,
                ),
            )
            return int(cur.lastrowid)

    def recent(self, session_id: str, limit: int = 5) -> list[MemoryRecord]:
        with self._connect() as con:
            rows = con.execute(
                """
                SELECT id, session_id, kind, content, metadata_json, created_at_utc
                FROM memories
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, int(limit)),
            ).fetchall()
        return [self._row(row) for row in reversed(rows)]

    def search(self, session_id: str, query: str, limit: int = 4) -> list[MemoryRecord]:
        query_tokens = _tokens(query)
        candidates = self.recent(session_id, limit=40)
        scored: list[tuple[int, int, MemoryRecord]] = []
        for idx, record in enumerate(candidates):
            overlap = len(query_tokens & _tokens(record.content))
            # Se conserva recencia como desempate.
            scored.append((overlap, idx, record))
        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        useful = [record for score, _, record in scored if score > 0]
        if not useful:
            useful = candidates[-limit:]
        return useful[:limit]

    def clear(self, session_id: str | None = None) -> None:
        with self._connect() as con:
            if session_id is None:
                con.execute("DELETE FROM memories")
            else:
                con.execute("DELETE FROM memories WHERE session_id = ?", (session_id,))

    @staticmethod
    def _row(row: sqlite3.Row) -> MemoryRecord:
        try:
            metadata = json.loads(row["metadata_json"])
        except Exception:
            metadata = {}
        return MemoryRecord(
            memory_id=int(row["id"]),
            session_id=str(row["session_id"]),
            kind=str(row["kind"]),
            content=str(row["content"]),
            metadata=metadata if isinstance(metadata, dict) else {},
            created_at_utc=str(row["created_at_utc"]),
        )


class MemoryManager:
    def __init__(self, db_path: str | Path):
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory(db_path)

    def context(self, session_id: str, query: str) -> dict[str, Any]:
        short = self.short_term.get(session_id)
        long = [item.to_dict() for item in self.long_term.search(session_id, query)]
        return {"short_term": short, "long_term": long}

    def remember_turn(
        self,
        session_id: str,
        *,
        user_query: str,
        assistant_summary: str,
        route: str,
        priority: str,
        decision: str,
    ) -> int:
        self.short_term.append(session_id, "user", user_query)
        self.short_term.append(session_id, "assistant", assistant_summary)
        content = (
            f"Ruta {route}; prioridad {priority}; decisión {decision}. "
            f"Resumen: {assistant_summary}"
        )
        return self.long_term.add(
            session_id,
            "case_turn",
            content,
            {"route": route, "priority": priority, "decision": decision},
        )
