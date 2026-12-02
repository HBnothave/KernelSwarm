"""Narrated demonstration edited from actual UI captures and editable deck frames."""
import json
import base64
import io
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
VIDEO = BUILD / "video-v1.3"
VIDEO.mkdir(exist_ok=True)
OUT = ROOT / "deliverables/v1.3-DEMO/DEMO-天空属于哈夫卡-算子蜂群KernelSwarm/demo"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "C:/Windows/Fonts/simhei.ttf"
BOLD = "C:/Windows/Fonts/simsun.ttc"
SCENES = json.loads((ROOT / "tools/video_script_v1_2.json").read_text("utf-8"))
SCENES[0]["image"]="v13-review/slide-01.png"
SCENES[7]["image"]="v13-review/slide-07.png"
SCENES[10]["image"]="v13-review/slide-16.png"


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


def frame(scene, index, source_image=None):
    canvas = Image.new("RGB", (1920, 1080), "#08090b")
    d = ImageDraw.Draw(canvas)
    titlefont = ImageFont.truetype(BOLD, 35)
    capfont = ImageFont.truetype(FONT, 30)
    small = ImageFont.truetype(FONT, 20)
    d.text((56, 30), scene["title"], font=titlefont, fill="#ffffff")
    d.text((1430, 38), "KernelSwarm 算子蜂群", font=small, fill="#c4c6cf")
    image = (source_image or Image.open(BUILD / scene["image"])).convert("RGB")
    w, h = image.size
    if h > w * 9 / 16:
        ch = int(w * 9 / 16)
        top = int((h - ch) * 0.25)
        image = image.crop((0, top, w, top + ch))
    image.thumbnail((1810, 852), Image.Resampling.LANCZOS)
    canvas.paste(image, ((1920 - image.width) // 2, 108 + (852 - image.height) // 2))
    d.text((58, 990), scene["caption"], font=capfont, fill="#f0f0fa")
    d.text((58, 1050), "真实界面与实测记录 / 操作节选与等待过程已剪辑 / 中文合成讲解", font=small, fill="#a9a9b2", anchor="ls")
    d.text((1840, 1033), f"{index+1:02}/{len(SCENES):02}", font=small, fill="#a9a9b2", anchor="rs")
    return canvas


def stamp(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main():
    times = [duration(BUILD / "voice-v1.2" / f"scene-{i+1:02}.wav") + .75 for i in range(len(SCENES))]
    total = sum(times)
    print("Narrated duration", total, flush=True)
    if total >= 178:
        raise RuntimeError("Narration exceeds three-minute delivery budget; shorten or re-synthesize")
    segments = []
    subtitle, cursor, script = [], 0., []
    for i, (scene, t) in enumerate(zip(SCENES, times)):
        segment = VIDEO / f"scene-{i+1:02}.mp4"
        if scene.get("clip"):
            frames = json.loads((BUILD / "screens" / (scene['clip'] + '_clip_json.json')).read_text('utf-8'))['frames']
            lines = []
            for k, item in enumerate(frames):
                still = VIDEO / f"scene-{i+1:02}-frame-{k:03}.png"
                frame(scene, i, Image.open(io.BytesIO(base64.b64decode(item['data'])))).save(still)
                span = max(.02, (frames[k+1]['time']-item['time'])/1000) if k+1 < len(frames) else max(.1, t-(item['time']-frames[0]['time'])/1000)
                lines.extend(["file '" + still.as_posix() + "'", f'duration {span:.6f}'])
            lines.append("file '" + still.as_posix() + "'")
            sequence = VIDEO / f"scene-{i+1:02}-frames.txt"
            sequence.write_text('\n'.join(lines), 'utf-8')
            video_input = ['-f','concat','-safe','0','-i',str(sequence)]
        else:
            still = VIDEO / f"scene-{i+1:02}.png"
            frame(scene, i).save(still)
            video_input = ["-loop", "1", "-framerate", "24", "-i", str(still)]
        run([*video_input, "-i", str(BUILD / "voice-v1.2" / f"scene-{i+1:02}.wav"),
             "-t", str(t), "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-r", "24", "-c:a", "aac", "-b:a", "128k", "-af", "apad", str(segment)])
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
    target = OUT / "demo_video.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", "-movflags", "+faststart", str(target)])
    (OUT / "demo_video.srt").write_text("\n".join(subtitle), "utf-8-sig")
    (OUT / "demo_video_script.md").write_text("# KernelSwarm 演示讲解稿\n\n" + "\n\n".join(script), "utf-8")
    (BUILD / "video-duration-v1.3.json").write_text(json.dumps({"seconds": total, "under_180s": total < 180,
        "resolution": "1920x1080", "fps": 24, "video": "H.264", "audio": "AAC", "source": "Actual browser screenshots, two live workflow clips and official-template deck; edited narrated walkthrough"}, indent=2), "utf-8")
    print("Video ready", target, "seconds", total, flush=True)


if __name__ == "__main__":
    main()
