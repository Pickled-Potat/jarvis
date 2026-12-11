from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SubtaskState:
    label: str
    retries_used: int = 0
    verdict_history: list[dict[str, Any]] = field(default_factory=list)
    evidence_paths: list[str] = field(default_factory=list)
    done: bool = False


@dataclass
class TaskMode:
    task_id: str
    subtasks: list[SubtaskState] = field(default_factory=list)
    current_index: int = 0
    max_retries: int = 2

    def add_subtask(self, label: str) -> dict:
        self.subtasks.append(SubtaskState(label=label))
        return self.snapshot()

    def current(self) -> SubtaskState | None:
        if 0 <= self.current_index < len(self.subtasks):
            return self.subtasks[self.current_index]
        return None

    def attach_evidence(self, path: str) -> dict:
        current = self.current()
        if current is None:
            raise IndexError("no current subtask")
        current.evidence_paths.append(path)
        return self.snapshot()

    def record_verdict(self, verdict: dict) -> dict:
        current = self.current()
        if current is None:
            raise IndexError("no current subtask")
        current.verdict_history.append(verdict)

        status = verdict.get("status")
        if status == "success":
            current.done = True
        elif status == "failure":
            current.retries_used += 1
        elif status == "ambiguous":
            current.done = False

        return self.snapshot()

    def advance(self) -> dict:
        current = self.current()
        if current is not None:
            current.done = True
        if self.current_index < len(self.subtasks):
            self.current_index += 1
        return self.snapshot()

    def is_complete(self) -> bool:
        return self.current_index >= len(self.subtasks)

    def snapshot(self) -> dict:
        return {
            "task_id": self.task_id,
            "current_index": self.current_index,
            "max_retries": self.max_retries,
            "is_complete": self.is_complete(),
            "subtasks": [
                {
                    "label": s.label,
                    "retries_used": s.retries_used,
                    "verdict_history": s.verdict_history,
                    "evidence_paths": s.evidence_paths,
                    "done": s.done,
                }
                for s in self.subtasks
            ],
        }
