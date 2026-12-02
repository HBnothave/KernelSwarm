"""最小权限与数据脱敏（T4.6，spec 4.3-1/2）。

上传 LLM 的代码/数据最小化与脱敏：命中敏感模式的内容被替换，敏感内容不外传。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_MASK = "***REDACTED***"
# 常见密钥形态（AK/SK、Bearer token、password=xxx、长十六进制）
_GENERIC_PATTERNS = (
    re.compile(r"(?i)(password|passwd|secret|token|api[_-]?key|ak|sk)\s*[=:]\s*\S+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]+"),
    re.compile(r"\b[0-9a-fA-F]{32,}\b"),
)


@dataclass
class Redactor:
    patterns: list[str] = field(default_factory=list)

    def redact(self, text: str) -> str:
        out = text
        for pat in _GENERIC_PATTERNS:
            out = pat.sub(_MASK, out)
        for kw in self.patterns:
            out = re.sub(re.escape(kw) + r"\s*[=:]\s*\S+", _MASK, out, flags=re.IGNORECASE)
        return out

    def minimize(self, text: str, max_chars: int = 4000) -> str:
        """最小化：截断超长内容后再脱敏，仅保留必要上下文。"""
        trimmed = text if len(text) <= max_chars else text[:max_chars] + "...[truncated]"
        return self.redact(trimmed)