"""结构化日志基座（T1.6）。

关键流程（生成/编译/验证/调优/材料）日志统一携带：
阶段(stage)、算子标识(operator)、状态(status)、耗时(duration_ms)。
"""

from __future__ import annotations

import json
import logging
import sys
import time
from dataclasses import dataclass, field
from typing import Iterator, Mapping


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        base = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        extra: Mapping[str, object] = getattr(record, "fields", {})
        base.update(extra)
        return json.dumps(base, ensure_ascii=False)


def get_logger(name: str = "ascendforge", level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(_JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(level)
    return logger


@dataclass
class FlowContext:
    """流程日志上下文，作为 context manager 记录一次阶段执行的耗时与状态。"""

    stage: str
    operator: str = "-"
    logger: logging.Logger = field(default_factory=get_logger)
    _t0: float = field(default=0.0, init=False)

    def __enter__(self) -> "FlowContext":
        self._t0 = time.perf_counter()
        self._emit("START", None)
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        status = "FAIL" if exc_type else "OK"
        self._emit(status, (time.perf_counter() - self._t0) * 1000.0)
        return False

    def _emit(self, status: str, duration_ms: float | None) -> None:
        fields = {"stage": self.stage, "operator": self.operator, "status": status}
        if duration_ms is not None:
            fields["duration_ms"] = round(duration_ms, 2)
        self.logger.info("flow", extra={"fields": fields})


def flow(stage: str, operator: str = "-") -> Iterator[FlowContext]:
    return FlowContext(stage=stage, operator=operator)