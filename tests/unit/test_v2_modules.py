"""V2 增量单元测试（T18.1）。"""

from __future__ import annotations

from ascendforge.domain.demo_recorder import DemoRecorder
from ascendforge.models.demo import AssetKind, DemoAsset, Storyboard, StoryboardSegment


def test_storyboard_build_ok():
    rec = DemoRecorder(out_dir="materials/_test_demo")
    sb = rec.build_storyboard(script_path="materials/AscendForge_DEMO脚本.md")
    assert len(sb.segments) == 6
    assert sb.duration_s <= 180
    assert all(s.end_s > s.start_s for s in sb.segments)


def test_storyboard_missing_script():
    rec = DemoRecorder()
    try:
        rec.build_storyboard(script_path="/nonexistent.md")
        assert False, "should raise"
    except FileNotFoundError as e:
        assert "DEMO_SCRIPT_MISSING" in str(e)


def test_record_demo_frame_playback():
    rec = DemoRecorder(out_dir="materials/_test_demo")
    sb = rec.build_storyboard(script_path="materials/AscendForge_DEMO脚本.md")
    trace = type("R", (), {"task_id": "t1"})()
    asset = rec.record_demo(sb, trace, has_recording_tool=False)
    assert asset.asset_kind in (AssetKind.FRAME_PLAYBACK, AssetKind.DATA_ONLY)
    assert asset.duration_s <= 180


def test_trim_to_180():
    segs = [StoryboardSegment(stage="a", start_s=0, end_s=200)]
    sb = Storyboard(segments=segs, total_seconds=180)  # 合规值，内部 duration 超长
    rec = DemoRecorder()
    trimmed = rec._trim_to_180(sb)
    assert trimmed.duration_s <= 180


def test_dump_replay():
    rec = DemoRecorder()
    sb = rec.build_storyboard(script_path="materials/AscendForge_DEMO脚本.md")
    asset = DemoAsset(asset_kind=AssetKind.DATA_ONLY, duration_s=10)
    path = rec.dump_replay(asset, sb)
    import json
    from pathlib import Path
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    assert "steps" in data and "timeline" in data


def test_validate_consistency_ok():
    rec = DemoRecorder()
    asset = DemoAsset(asset_kind=AssetKind.DATA_ONLY, duration_s=100, script_consistent=True)
    assert rec.validate_consistency(asset)


def test_validate_consistency_too_long():
    from pydantic import ValidationError
    try:
        DemoAsset(asset_kind=AssetKind.DATA_ONLY, duration_s=200, script_consistent=True)
        assert False, "should reject >180"
    except ValidationError:
        pass