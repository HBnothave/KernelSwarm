"""统一能力探测 `CapabilityProbe`（T12.5，design 6.3.2 组九）。

只读探测 recording_tool / screenshot_tool / workswarm_sdk / command_allowlist，
缺失即 False 并写入 notes，不抛异常、不硬依赖 GUI。
"""

from __future__ import annotations

import importlib
import shutil

from ascendforge.config.settings import Settings
from ascendforge.models.compliance import CapabilityReport


def _probe_tool(names: tuple[str, ...]) -> bool:
    for n in names:
        if shutil.which(n):
            return True
    return False


def probe_capabilities(settings: Settings) -> CapabilityReport:
    """探测四类能力；无外部工具环境仍返回 4 项 bool + 降级说明。"""
    recording = _probe_tool(("ffmpeg", "screencap", "recordmydesktop"))
    screenshot = True  # PIL 已在基座依赖中
    workswarm = False
    try:
        importlib.import_module("openjiuwen")
    except Exception:
        pass
    # 注：WorkSwarm 是 openjiuwen 的子模块，SDK 未确认前仅做 import 探测
    try:
        importlib.import_module("openjiuwen.workswarm")
        workswarm = True
    except Exception:
        pass

    allowlist = bool(settings.exec.allowlist)

    notes: list[str] = []
    if not recording:
        notes.append("录屏工具不可用，演示资产将降级为 frame_playback / data_only")
    if not workswarm:
        notes.append("WorkSwarm SDK 未探测到，采用默认 builtin 后端；采用状态须诚实标注")
    if not allowlist:
        notes.append("命令白名单为空，运行证据采集可能受限")

    return CapabilityReport(
        recording_tool=recording,
        screenshot_tool=screenshot,
        workswarm_sdk=workswarm,
        command_allowlist=allowlist,
        notes="; ".join(notes) or "全部能力就绪",
    )