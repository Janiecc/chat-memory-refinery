"""Memory output contract and local-only JSONL implementation."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Protocol


class MemorySink(Protocol):
    def ensure_project(self, name: str) -> str:
        ...

    def create_memory(self, memory: dict[str, Any]) -> Any:
        ...

    def update_memory(self, memory: dict[str, Any]) -> Any:
        ...


def _reject_repository_output(path: Path) -> None:
    """A safety guard for accidental staging of sensitive output."""
    for ancestor in (path.parent, *path.parent.parents):
        if (ancestor / ".git").exists():
            raise ValueError("candidate output must be outside a Git checkout")


class JsonlSink:
    """Collect candidates and publish exactly once, using mode 0600.

    Candidates are review items, not automatically admitted long-term memory.
    The default sink is offline; it never uses HTTP or repository credentials.
    """

    def __init__(self, path: Path):
        self.path = Path(path).expanduser().resolve()
        _reject_repository_output(self.path)
        self._rows: list[dict[str, Any]] = []
        self._ids: set[str] = set()

    def ensure_project(self, name: str) -> str:
        return name

    def create_memory(self, memory: dict[str, Any]) -> str:
        candidate_id = memory["candidate_id"]
        if candidate_id in self._ids:
            raise ValueError("duplicate candidate ID")
        self._ids.add(candidate_id)
        self._rows.append(dict(memory))
        return candidate_id

    def update_memory(self, memory: dict[str, Any]) -> Any:
        raise NotImplementedError("JSONL is an append-only candidate export")

    def commit(self) -> int:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # O_EXCL ensures that a second run cannot overwrite a previous export.
        fd = os.open(str(self.path),
                     os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                for row in self._rows:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        except BaseException:
            self.path.unlink(missing_ok=True)
            raise
        return len(self._rows)
