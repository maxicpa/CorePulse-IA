import json
import sqlite3
from contextlib import closing

from corepulse_ai.agent.memory import LongTermMemory, _tokens
from corepulse_ai.agent.semantic import DIMENSIONS, MODEL_NAME

CASE = "La portátil se apaga por sobrecalentamiento durante cargas intensivas."
QUERY = "El ordenador se calienta demasiado y termina apagándose."


def test_real_embeddings_retrieve_a_paraphrase_without_shared_words_after_restart(tmp_path):
    assert not (_tokens(CASE) & _tokens(QUERY))
    path = tmp_path / "memory.sqlite3"
    original = LongTermMemory(path)
    expected = original.add("A", "case_turn", CASE)
    original.add("A", "case_turn", "La impresora atasca papel al recibir documentos.")
    resumed = LongTermMemory(path)
    result = resumed.search("A", QUERY, limit=1)
    assert result and result[0].memory_id == expected
    assert result[0].similarity_score >= 0.25
    assert resumed.last_retrieval["method"] == "semantic"
    assert resumed.last_retrieval["model"] == MODEL_NAME
    assert resumed.last_retrieval["dimensions"] == DIMENSIONS


def test_semantic_recall_searches_beyond_forty_recent_turns(tmp_path):
    memory = LongTermMemory(tmp_path / "memory.sqlite3")
    first = memory.add("long", "case_turn", CASE)
    for i in range(45):
        memory.add("long", "case_turn", f"Inventario de suministros de oficina: lote de papel número {i}.")
    result = memory.search("long", QUERY, limit=1)
    assert result[0].memory_id == first
    assert memory.last_retrieval["candidate_count"] == 46


def test_semantic_recall_keeps_sessions_isolated(tmp_path):
    memory = LongTermMemory(tmp_path / "memory.sqlite3")
    expected = memory.add("A", "case_turn", CASE)
    memory.add("B", "case_turn", CASE)
    assert [r.memory_id for r in memory.search("A", QUERY)] == [expected]
    assert memory.search("C", QUERY) == []


def test_legacy_memory_is_migrated_without_losing_antecedents(tmp_path):
    path = tmp_path / "old.sqlite3"
    with closing(sqlite3.connect(path)) as con:
        con.execute("CREATE TABLE memories (id INTEGER PRIMARY KEY, session_id TEXT, kind TEXT, content TEXT, metadata_json TEXT, created_at_utc TEXT)")
        con.execute("INSERT INTO memories VALUES (1, ?, ?, ?, ?, ?)", ("A", "case_turn", CASE, "{}", "2026-01-01"))
        con.commit()
    memory = LongTermMemory(path)
    assert memory.search("A", QUERY, limit=1)[0].memory_id == 1
    with closing(sqlite3.connect(path)) as con:
        vector, model = con.execute("SELECT embedding_json, embedding_model FROM memories WHERE id=1").fetchone()
    assert len(json.loads(vector)) == DIMENSIONS and model == MODEL_NAME


def test_unrelated_context_is_not_used_as_recency_fallback(tmp_path):
    memory = LongTermMemory(tmp_path / "memory.sqlite3")
    memory.add("A", "case_turn", CASE)
    assert not memory.search("A", "Receta de pastel de chocolate con harina, huevos y azúcar")
