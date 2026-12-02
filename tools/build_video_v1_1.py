"""Narrated demonstration edited from actual UI captures and editable deck frames."""
import json
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
VIDEO = BUILD / "video-v1.1"
VIDEO.mkdir(exist_ok=True)
OUT = ROOT / "deliverables/v1.1"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "C:/Windows/Fonts/msyh.ttc"
BOLD = "C:/Windows/Fonts/msyhbd.ttc"
SCENES = json.loads((ROOT / "tools/video_script_v1_1.json").read_text("utf-8"))


def run(args):
    result = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-5000:])


def duration(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def wrap(text, max_width, font, draw):
    lines, line = [], ""
    for c in text:
        if draw.textlength(line + c, font=font) > max_width and line:
            lines.append(line)
            line = c
        else:
            line += c
    if line:
        lines.append(line)
    return lines


def frame(scene, index):
    canvas = Image.new("RGB", (1600, 900), "#102b38")
    d = ImageDraw.Draw(canvas)
    titlefont = ImageFont.truetype(BOLD, 29)
    capfont = ImageFont.truetype(FONT, 25)
    small = ImageFont.truetype(FONT, 17)
    d.text((46, 25), scene["title"], font=titlefont, fill="#ffffff")
    d.text((1190, 33), "KernelSwarm 算子蜂群", font=small, fill="#a9c4ce")
    image = Image.open(BUILD / scene["image"]).convert("RGB")
    image.thumbnail((1508, 710), Image.Resampling.LANCZOS)
    canvas.paste(image, ((1600 - image.width) // 2, 90 + (710 - image.height) // 2))
    d.text((48, 825), scene["caption"], font=capfont, fill="#e3efef")
    d.text((48, 875), "实际运行界面与上板结果 · 操作节选与等待过程已剪辑 · 中文合成讲解", font=small, fill="#92b0bd", anchor="ls")
    d.text((1535, 861), f"{index+1:02}/{len(SCENES):02}", font=small, fill="#92b0bd", anchor="rs")
    return canvas


def stamp(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main():
    times = [duration(BUILD / "voice-v1.1" / f"scene-{i+1:02}.wav") + .75 for i in range(len(SCENES))]
    total = sum(times)
    print("Narrated duration", total, flush=True)
    if total >= 178:
        raise RuntimeError("Narration exceeds three-minute delivery budget; shorten or re-synthesize")
    segments = []
    subtitle, cursor, script = [], 0., []
    for i, (scene, t) in enumerate(zip(SCENES, times)):
        still = VIDEO / f"scene-{i+1:02}.png"
        frame(scene, i).save(still)
        segment = VIDEO / f"scene-{i+1:02}.mp4"
        run(["-loop", "1", "-framerate", "24", "-i", str(still), "-i", str(BUILD / "voice-v1.1" / f"scene-{i+1:02}.wav"),
             "-t", str(t), "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "128k", "-af", "apad", str(segment)])
        segments.append(segment)
        # External verbatim subtitles for review and accessibility.
        phrases = [s.strip() for s in scene["voice"].replace("。", "。|").split("|") if s.strip()]
        weight = sum(len(s) for s in phrases)
        local = cursor
        for phrase in phrases:
            span = (t - .75) * len(phrase) / weight
            subtitle.extend([str(len([x for x in subtitle if " --> " in x]) + 1), f"{stamp(local)} --> {stamp(local+span)}", phrase, ""])
            local += span
        script.append(f"{stamp(cursor)} – {stamp(cursor+t)}  {scene['title']}\n\n{scene['voice']}\n")
        cursor += t
        print("Encoded scene", i + 1, round(t, 1), flush=True)
    concat = VIDEO / "concat.txt"
    concat.write_text("\n".join("file '" + p.as_posix() + "'" for p in segments), "utf-8")
    target = OUT / "KernelSwarm_3分钟演示.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", "-movflags", "+faststart", str(target)])
    (OUT / "KernelSwarm_演示字幕.srt").write_text("\n".join(subtitle), "utf-8-sig")
    (OUT / "KernelSwarm_演示讲解稿.md").write_text("# KernelSwarm 演示讲解稿\n\n" + "\n\n".join(script), "utf-8")
    (BUILD / "video-duration-v1.1.json").write_text(json.dumps({"seconds": total, "under_180s": total < 180,
        "resolution": "1600x900", "fps": 24, "video": "H.264", "audio": "AAC", "source": "Actual browser captures and authored deck; edited narration walkthrough"}, indent=2), "utf-8")
    print("Video ready", target, "seconds", total, flush=True)


if __name__ == "__main__":
    main()
