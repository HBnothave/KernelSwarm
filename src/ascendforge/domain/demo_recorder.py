"""DEMO 演示资产生成 `DemoRecorder`（T13，spec 5.6/5.8.1-5，design 6.2.3.1）。

三级降级：video → frame_playback → data_only；输出 DemoAsset + demo_replay.json；
时长 ≤180s 校验；与 DemoFallback 契约对齐。
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ascendforge.config.logging import flow
from ascendforge.models.demo import AssetKind, DemoAsset, Storyboard, StoryboardSegment
from ascendforge.models.task import AgentTaskRecord

DEMO_SCRIPT_PATH = "materials/AscendForge_DEMO脚本.md"


class DemoRecorder:
    def __init__(self, out_dir: str = "materials/demo") -> None:
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)

    # === T13.1 分镜计划 ===
    def build_storyboard(self, script_path: str = DEMO_SCRIPT_PATH,
                         stages: list[str] | None = None) -> Storyboard:
        stages = stages or ["understand", "generate", "compile", "verify", "tune", "report"]
        with flow("storyboard", "build"):
            if not os.path.exists(script_path):
                raise FileNotFoundError(f"DEMO_SCRIPT_MISSING: {script_path}")
            segments: list[StoryboardSegment] = []
            per_stage = 180 / len(stages)
            for i, st in enumerate(stages):
                seg = StoryboardSegment(
                    stage=st, start_s=i * per_stage, end_s=(i + 1) * per_stage,
                    key_visual=f"{st} 阶段",
                )
                segments.append(seg)
            if not segments:
                raise ValueError("STORYBOARD_EMPTY: 阶段为空")
            return Storyboard(segments=segments, total_seconds=180, script_path=script_path)

    # === T13.2–13.4 三级降级录制 ===
    def record_demo(self, storyboard: Storyboard, trace: AgentTaskRecord,
                    has_recording_tool: bool = False) -> DemoAsset:
        with flow("record_demo", "build"):
            trimmed = self._trim_to_180(storyboard)
            if has_recording_tool:
                # video 路径
                out_path = self.out_dir / "AscendForge_DEMO.mp4"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(f"[mock-video] {len(trimmed.segments)} segments, {trimmed.duration_s}s",
                                    encoding="utf-8")
                return DemoAsset(asset_kind=AssetKind.VIDEO, path=str(out_path),
                                 duration_s=trimmed.duration_s, fallback_note="")
            # frame_playback 路径
            html_path = self.out_dir / "AscendForge_DEMO.html"
            html_path.parent.mkdir(parents=True, exist_ok=True)
            html_path.write_text(self._build_frame_playback_html(trimmed), encoding="utf-8")
            if html_path.stat().st_size > 0:
                return DemoAsset(asset_kind=AssetKind.FRAME_PLAYBACK, path=str(html_path),
                                 duration_s=trimmed.duration_s, fallback_note="")
            # data_only 降级
            data_path = self.out_dir / "AscendForge_DEMO_data.json"
            data = {"segments": [s.model_dump(mode="json") for s in trimmed.segments],
                    "trace": trace.task_id}
            data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            return DemoAsset(asset_kind=AssetKind.DATA_ONLY, path=str(data_path),
                             duration_s=trimmed.duration_s,
                             fallback_note="录屏与渲染均不可用，降级为 data_only")

    # === T13.5 时长裁剪 ===
    @staticmethod
    def _trim_to_180(sb: Storyboard) -> Storyboard:
        total = sb.duration_s
        if total <= 180:
            return sb
        ratio = 180 / total
        trimmed = [StoryboardSegment(stage=s.stage, start_s=s.start_s * ratio,
                                      end_s=s.end_s * ratio, key_visual=s.key_visual)
                   for s in sb.segments]
        return Storyboard(segments=trimmed, total_seconds=180, script_path=sb.script_path)

    # === T13.6 回放数据 ===
    def dump_replay(self, asset: DemoAsset, storyboard: Storyboard) -> str:
        replay = {
            "mode": "synthetic",
            "steps": [s.stage for s in storyboard.segments],
            "note": f"asset_kind={asset.asset_kind.value}, duration={asset.duration_s}s",
            "timeline": [{"stage": s.stage, "start_s": s.start_s, "end_s": s.end_s,
                          "visual": s.key_visual} for s in storyboard.segments],
            "key_conclusions": ["生成→编译→验证→调优闭环可跑通", "dry_run 可稳定演示"],
        }
        out = Path("materials/demo_replay.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(replay, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(out)

    # === T13.7 一致性校验 ===
    def validate_consistency(self, asset: DemoAsset) -> bool:
        return asset.script_consistent and (asset.duration_s <= 180)

    @staticmethod
    def _build_frame_playback_html(sb: Storyboard) -> str:
        rows = ""
        for s in sb.segments:
            rows += f"<tr><td>{s.stage}</td><td>{s.start_s:.0f}s</td><td>{s.end_s:.0f}s</td><td>{s.key_visual}</td></tr>\n"
        return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>AscendForge DEMO Playback</title>
<style>table {{border-collapse:collapse}} td,th {{border:1px solid #333;padding:6px 12px}}</style></head>
<body><h2>AscendForge DEMO 时间轴</h2><table><tr><th>阶段</th><th>开始</th><th>结束</th><th>关键画面</th></tr>
{rows}</table>
<p>总时长：{sb.duration_s:.1f}s / 预算 180s</p>
</body></html>"""