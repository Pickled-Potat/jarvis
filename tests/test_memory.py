import json

import pytest

from jarvis.memory import LocalMemory
from jarvis.memory.store import JsonlMemoryStore


def test_store_writes_explicit_non_sensitive_fact(tmp_path):
    store = JsonlMemoryStore(tmp_path / "facts.jsonl")

    assert store.remember("I prefer concise answers.") is True
    assert json.loads((tmp_path / "facts.jsonl").read_text()) == {
        "fact": "I prefer concise answers."
    }


def test_store_rejects_secret_like_fact(tmp_path):
    store = JsonlMemoryStore(tmp_path / "facts.jsonl")

    assert store.remember("My API key is abc123") is False
    assert not (tmp_path / "facts.jsonl").exists()


def test_store_recalls_relevant_facts_only(tmp_path):
    store = JsonlMemoryStore(tmp_path / "facts.jsonl")
    store.remember("I prefer concise answers.")
    store.remember("My project uses Python.")
    store.remember("I like dark mode.")

    assert store.build_context("Help with my Python project") == (
        "- My project uses Python."
    )


@pytest.mark.asyncio
async def test_local_memory_uses_given_path(tmp_path):
    memory = LocalMemory(tmp_path / "facts.jsonl")

    await memory.record("I prefer concise answers.")

    assert await memory.recall("Give a concise answer") == (
        "- I prefer concise answers."
    )


def test_only_explicit_memory_requests_are_extracted():
    from jarvis.agent.loop import _explicit_memory_fact

    assert _explicit_memory_fact("remember that I prefer concise answers") == (
        "I prefer concise answers"
    )
    assert _explicit_memory_fact("What is the weather?") is None
