from pathlib import Path

from corepulse_ai.agent.memory import LongTermMemory, MemoryManager, ShortTermMemory


def test_short_term_memory_is_bounded():
    mem = ShortTermMemory(max_events=3)
    for i in range(5):
        mem.append("s1", "user", f"mensaje {i}")
    values = mem.get("s1", limit=10)
    assert len(values) == 3
    assert values[-1]["content"] == "mensaje 4"


def test_long_term_memory_persists_and_retrieves(tmp_path):
    db = tmp_path / "memory.sqlite3"
    mem1 = LongTermMemory(db)
    mem1.add("INC-1", "case_turn", "CPU con temperatura alta", {"priority": "high"})

    mem2 = LongTermMemory(db)
    rows = mem2.search("INC-1", "temperatura CPU")
    assert rows
    assert rows[0].metadata["priority"] == "high"


def test_memory_manager_returns_short_and_long_context(tmp_path):
    manager = MemoryManager(tmp_path / "memory.sqlite3")
    manager.remember_turn(
        "INC-2",
        user_query="Diagnostica CPU",
        assistant_summary="CPU con uso elevado.",
        route="cpu",
        priority="medium",
        decision="diagnosticar_antes_de_cambiar",
    )
    context = manager.context("INC-2", "CPU")
    assert context["short_term"]
    assert context["long_term"]
