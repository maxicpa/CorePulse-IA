\
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..observability import span
from ..sanitization import sanitize_context
from ..conversation import MAX_MESSAGES, MAX_CHARS_PER_MESSAGE
from .semantic import DIMENSIONS, MIN_SIMILARITY, MODEL_NAME, get_encoder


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
    similarity_score: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "session_id": self.session_id,
            "kind": self.kind,
            "content": self.content,
            "metadata": self.metadata,
            "created_at_utc": self.created_at_utc,
            "similarity_score": self.similarity_score,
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
        self.last_retrieval: dict[str, Any] = {}

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        con = sqlite3.connect(self.path)
        try:
            con.row_factory = sqlite3.Row
            # El contexto SQLite confirma o revierte, pero no cierra la conexión.
            with con:
                yield con
        finally:
            con.close()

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
                    created_at_utc TEXT NOT NULL,
                    embedding_json TEXT,
                    embedding_model TEXT
                )
                """
            )
            columns = {row["name"] for row in con.execute("PRAGMA table_info(memories)")}
            for name in ("embedding_json", "embedding_model"):
                if name not in columns:
                    con.execute(f"ALTER TABLE memories ADD COLUMN {name} TEXT")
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
        with span("memory.embed"):
            vector = get_encoder().encode([clean])[0]
        with span("memory.sqlite_insert"):
            with self._connect() as con:
                cur = con.execute(
                    """
                    INSERT INTO memories(session_id, kind, content, metadata_json, created_at_utc, embedding_json, embedding_model)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id,
                        str(kind),
                        clean,
                        json.dumps(safe_metadata, ensure_ascii=False, sort_keys=True),
                        created,
                        json.dumps(vector),
                        MODEL_NAME,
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
        # El filtro de sesión se aplica antes de comparar vectores.
        with self._connect() as con:
            rows = con.execute(
                "SELECT * FROM memories WHERE session_id = ? ORDER BY id DESC", (session_id,)
            ).fetchall()
        self.last_retrieval = {"method": "semantic", "backend": "fastembed", "model": MODEL_NAME,
                               "dimensions": DIMENSIONS, "metric": "cosine",
                               "threshold": MIN_SIMILARITY, "candidate_count": len(rows), "hits": []}
        if not rows or limit <= 0:
            return []
        if not query.strip():
            self.last_retrieval["method"] = "recent_empty_query"
            return [self._row(row) for row in rows[:limit]]
        encoder = get_encoder()
        missing = [row for row in rows if row["embedding_model"] != MODEL_NAME or not row["embedding_json"]]
        repaired = {}
        if missing:
            vectors = encoder.encode([row["content"] for row in missing])
            repaired = {int(row["id"]): vector for row, vector in zip(missing, vectors)}
            with self._connect() as con:
                con.executemany(
                    "UPDATE memories SET embedding_json = ?, embedding_model = ? WHERE id = ? AND session_id = ?",
                    [(json.dumps(vector), MODEL_NAME, memory_id, session_id)
                     for memory_id, vector in repaired.items()])
        query_vector = encoder.encode([query])[0]
        scored = []
        for row in rows:
            record = self._row(row)
            vector = repaired.get(record.memory_id)
            if vector is None:
                vector = json.loads(row["embedding_json"])
            if len(vector) != DIMENSIONS:
                raise ValueError("Dimensión incorrecta en el embedding persistido.")
            score = sum(a * b for a, b in zip(query_vector, vector))
            if score >= MIN_SIMILARITY:
                record.similarity_score = round(score, 6)
                scored.append((score, record.memory_id, record))
        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        found = [record for _, _, record in scored[:limit]]
        self.last_retrieval["hits"] = [{"memory_id": r.memory_id, "score": r.similarity_score} for r in found]
        return found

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
        recent_queries = [event["content"] for event in short if event["role"] == "user"]
        search_query = query
        if recent_queries:
            search_query += "\nConsulta anterior de esta sesión: " + recent_queries[-1][:350]
        long = [item.to_dict() for item in self.long_term.search(session_id, search_query)]
        retrieval = dict(self.long_term.last_retrieval)
        retrieval["expanded_with_short_term"] = bool(recent_queries)
        return {"short_term": short, "long_term": long, "retrieval": retrieval}

    @staticmethod
    def llm_history(context: dict[str, Any]) -> list[dict[str, str]]:
        """Reserva contexto persistido sin sustituir los sensores actuales."""
        short = context["short_term"]
        records = context["long_term"]
        if not records:
            return short[-MAX_MESSAGES:]
        content = "Antecedentes persistidos de esta sesión; no son telemetría actual. " + " ".join(
            sanitize_context(record["content"], 350) for record in records[:3])
        return [{"role": "assistant", "content": sanitize_context(content, MAX_CHARS_PER_MESSAGE)},
                *short[-(MAX_MESSAGES - 1):]]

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
            f"Solicitud: {user_query}. "
            f"Resumen: {assistant_summary}"
        )
        return self.long_term.add(
            session_id,
            "case_turn",
            content,
            {"route": route, "priority": priority, "decision": decision},
        )
