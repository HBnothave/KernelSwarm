"""openJiuwen 运行时适配层（T1.5）。

以可插拔适配器封装 openJiuwen 的编排/工具/记忆能力，隔离底座差异：
- 若安装并可用 openjiuwen SDK，则委托其能力；
- 否则回退到内置轻量实现（stub），保证 dry_run 与离线环境可运行。
LLM provider 可替换（spec 4.5-3）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol

from ascendforge.config.settings import LLMConfig, Settings


class LLMProvider(Protocol):
    """LLM 提供方协议，便于替换为 openjiuwen / openai 兼容实现。"""

    def generate(self, prompt: str, system: str = "", max_tokens: int = 2048) -> str: ...


@dataclass
class StubLLMProvider:
    """离线占位实现：基于规则回显，保证无网络环境可跑通链路。"""

    model: str = "ascendforge-stub"

    def generate(self, prompt: str, system: str = "", max_tokens: int = 2048) -> str:
        head = (prompt.strip().splitlines() or [""])[0][:80]
        return f"[stub:{self.model}] {head}"


@dataclass
class ToolRegistry:
    """工具注册表：openJiuwen 工具调用能力的轻量替身。"""

    _tools: dict[str, Callable[..., object]] = field(default_factory=dict)

    def register(self, name: str, fn: Callable[..., object]) -> None:
        self._tools[name] = fn

    def names(self) -> list[str]:
        return sorted(self._tools)

    def call(self, name: str, *args: object, **kwargs: object) -> object:
        if name not in self._tools:
            raise KeyError(f"未注册的工具: {name}")
        return self._tools[name](*args, **kwargs)


def _build_provider(cfg: LLMConfig) -> LLMProvider:
    if cfg.provider == "openjiuwen":
        try:  # pragma: no cover - 依赖外部 SDK
            import openjiuwen  # type: ignore

            if hasattr(openjiuwen, "LLM"):
                return openjiuwen.LLM(model=cfg.model)  # type: ignore[no-any-return]
        except Exception:
            return StubLLMProvider(model=cfg.model)
    return StubLLMProvider(model=cfg.model)


@dataclass
class OJAdapter:
    """openJiuwen 能力统一入口（编排/工具/记忆/LLM）。"""

    settings: Settings
    llm: LLMProvider = field(init=False)
    tools: ToolRegistry = field(default_factory=ToolRegistry)
    backend: str = "stub"
    _memory: dict[str, list[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.llm = _build_provider(self.settings.llm)
        try:  # pragma: no cover - 探测可选底座
            import openjiuwen  # type: ignore  # noqa: F401

            self.backend = "openjiuwen"
        except Exception:
            self.backend = "stub"

    # ---- 记忆能力 ----
    def remember(self, key: str, value: str) -> None:
        self._memory.setdefault(key, []).append(value)

    def recall(self, key: str) -> list[str]:
        return list(self._memory.get(key, []))

    # ---- LLM 能力 ----
    def generate(self, prompt: str, system: str = "") -> str:
        return self.llm.generate(prompt, system=system, max_tokens=self.settings.llm.max_tokens)

    # ---- 编排能力（被 WorkflowEngine 复用）----
    def describe_capabilities(self) -> dict[str, object]:
        return {
            "backend": self.backend,
            "llm_provider": self.settings.llm.provider,
            "tools": self.tools.names(),
            "memory_keys": sorted(self._memory),
        }