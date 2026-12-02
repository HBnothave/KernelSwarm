"""经验库 `ExperienceKB`（T8.5，spec 5.5.1-3）。

错误处置与瓶颈经验写入与召回（键=错误特征 / 瓶颈类型），命中经验时复用而非重复试错。
"""

from __future__ import annotations

import json
from pathlib import Path

from ascendforge.models.task import ExperienceEntry


class ExperienceKB:
    def __init__(self, path: str | Path = "workspace/experience.json") -> None:
        self.path = Path(path)
        self._entries: dict[str, ExperienceEntry] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            for item in raw:
                entry = ExperienceEntry(**item)
                self._entries[entry.key] = entry

    def _flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps([e.model_dump(mode="json") for e in self._entries.values()],
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def record_experience(self, entry: ExperienceEntry | None = None, *, key: str = "",
                          kind: str = "diagnosis", solution: str = "") -> ExperienceEntry:
        if entry is None:
            entry = ExperienceEntry(key=key, kind=kind, solution=solution)
        existing = self._entries.get(entry.key)
        if existing is not None:
            existing.hits += 1
            if entry.solution and entry.solution not in existing.solution:
                existing.solution += "; " + entry.solution
            self._flush()
            return existing
        self._entries[entry.key] = entry
        self._flush()
        return entry

    def recall_experience(self, key: str) -> list[ExperienceEntry]:
        hit = self._entries.get(key)
        if hit is None:
            return []
        hit.hits += 1
        return [hit]

    def size(self) -> int:
        return len(self._entries)