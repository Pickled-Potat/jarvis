"""Local, append-only storage for explicit durable memories."""

from __future__ import annotations

import json
import re
from pathlib import Path

_SECRET_PATTERN = re.compile(
    r"\b(password|passwd|secret|api[_ -]?key|token|private[_ -]?key|"
    r"access[_ -]?key|credential)\b",
    re.IGNORECASE,
)
_WORDS = re.compile(r"[a-z0-9]{2,}")


class JsonlMemoryStore:
    def __init__(self, path: Path):
        self.path = path

    def remember(self, fact: str) -> bool:
        fact = " ".join(fact.split()).strip()
        if not fact or _SECRET_PATTERN.search(fact):
            return False

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps({"fact": fact}, ensure_ascii=False) + "\n")
        return True

    def search(self, context: str, limit: int = 5) -> list[str]:
        if not self.path.exists():
            return []

        query_words = set(_WORDS.findall(context.lower()))
        matches: list[tuple[int, str]] = []

        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                fact = str(json.loads(line)["fact"]).strip()
            except (json.JSONDecodeError, KeyError, TypeError):
                continue

            score = len(query_words & set(_WORDS.findall(fact.lower())))
            if score:
                matches.append((score, fact))

        matches.sort(key=lambda item: item[0], reverse=True)
        return [fact for _, fact in matches[:limit]]

    def build_context(self, context: str) -> str:
        facts = self.search(context)
        return "\n".join(f"- {fact}" for fact in facts)
