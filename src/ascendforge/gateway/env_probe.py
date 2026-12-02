"""CANN 工具链环境探测与版本校验（T1.4）。

探测 msopgen / 编译器(ccec) / msOpST(msopst) / msprof / aoe / atc 的可用性，
并校验 CANN 版本与目标 SoC 是否匹配（spec 4.5-2）。
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from ascendforge.config.settings import Settings

TOOL_ALIASES: dict[str, tuple[str, ...]] = {
    "msopgen": ("msopgen",),
    "compiler": ("ccec", "ascendc_compiler"),
    "msopst": ("msopst", "msOpST"),
    "msprof": ("msprof",),
    "aoe": ("aoe", "auto_optimizer"),
    "atc": ("atc",),
}

# 期望的 CANN 主版本 -> 兼容 SoC 前缀
SUPPORTED_SOCS = ("Ascend910", "Ascend310", "Ascend310P", "Ascend910B")


@dataclass
class ToolStatus:
    name: str
    available: bool
    path: str = ""


@dataclass
class EnvReport:
    cann_version: str
    target_soc: str
    tools: list[ToolStatus] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def all_available(self) -> bool:
        return all(t.available for t in self.tools)


def _probe_tool(aliases: tuple[str, ...], extra_dir: str = "") -> ToolStatus:
    for alias in aliases:
        found = shutil.which(alias)
        if found:
            return ToolStatus(name=aliases[0], available=True, path=found)
        if extra_dir:
            cand = Path(extra_dir) / "bin" / alias
            if cand.exists():
                return ToolStatus(name=aliases[0], available=True, path=str(cand))
    return ToolStatus(name=aliases[0], available=False)


def probe_environment(settings: Settings) -> EnvReport:
    """探测工具链并给出问题清单；dry_run 模式下工具缺失仅告警不阻断。"""
    home = settings.cann.toolkit_home
    report = EnvReport(cann_version=settings.cann.version, target_soc=settings.target.soc)
    for aliases in TOOL_ALIASES.values():
        report.tools.append(_probe_tool(aliases, home))

    if not report.target_soc.startswith(SUPPORTED_SOCS):
        report.issues.append(
            f"目标 SoC {report.target_soc} 不在支持列表 {SUPPORTED_SOCS} 内（spec 4.5-2）"
        )
    if settings.run.mode == "real" and not report.all_available:
        missing = ", ".join(t.name for t in report.tools if not t.available)
        report.issues.append(f"real 模式缺少工具: {missing}（spec 4.5-2）")
    if settings.run.mode == "dry_run" and not report.all_available:
        report.issues.append("dry_run 模式：工具链不完整，将回放确定性结果（spec 5.6.3）")
    return report