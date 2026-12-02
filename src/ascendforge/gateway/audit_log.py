"""审计日志（T4.5，spec 4.3-4）。

记录每次工具调用的时间、输入摘要、执行动作与结果状态。
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AuditEntry:
    timestamp: float
    action: str
    input_summary: str
    status: str
    detail: str = ""


@dataclass
class AuditLog:
    path: str | Path = "workspace/audit.log.jsonl"
    entries: list[AuditEntry] = field(default_factory=list)

    def record(self, action: str, input_summary: str, status: str, detail: str = "") -> AuditEntry:
        entry = AuditEntry(
            timestamp=time.time(), action=action,
            input_summary=input_summary[:200], status=status, detail=detail[:500],
        )
        self.entries.append(entry)
        p = Path(self.path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry.__dict__, ensure_ascii=False) + "\n")
        return entry

    def count(self) -> int:
        return len(self.entries)