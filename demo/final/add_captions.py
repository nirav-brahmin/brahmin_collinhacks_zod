"""Burn captions (the narration text) into the narrated video, timed to each spoken clip.

Run right after build_narrated.py (it reads that build's clip list):
    VOICE="Ava (Premium)" .venv/bin/python demo/final/build_narrated.py
    .venv/bin/python demo/final/add_captions.py "demo/final/Brahmin-Coding-Task-Factory-demo.mp4" "<output.mp4>"
"""
import json, pathlib, re, subprocess, sys
import imageio_ffmpeg

HERE = pathlib.Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
meta = json.loads((HERE / "narration.json").read_text())
clips = [l[6:-1] for l in (HERE / "build" / "clips.txt").read_text().splitlines() if l.startswith("file '")]
assert len(clips) == len(meta), f"{len(clips)} clips vs {len(meta)} narration entries"


def dur(p: str) -> float:
    out = subprocess.run([FF, "-i", p], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def ts(t: float) -> str:
    h, rem = divmod(t, 3600); m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def wrap(text: str, width: int = 95) -> str:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    return "\\N".join(lines)


events, t = [], 0.0
for clip, m in zip(clips, meta):
    d = dur(clip)
    text = m["narration"]
    # long narrations are split into sentence groups so at most 3 lines show at once
    sents = re.split(r"(?<=[.!?])\s+", text)
    groups, cur = [], ""
    for s_ in sents:
        if len(cur) + len(s_) > 260 and cur:
            groups.append(cur); cur = s_
        else:
            cur = f"{cur} {s_}".strip()
    groups.append(cur)
    total_chars = sum(len(g) for g in groups)
    start = t + 0.3
    for g in groups:
        span = (d - 0.6) * len(g) / total_chars
        events.append((start, start + span, wrap(g)))
        start += span
    t += d

ass = HERE / "build" / "captions.ass"
ass.write_text("""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Helvetica Neue,34,&H00F3F4F6,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,3,14,0,2,150,150,42,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "".join(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{txt}\n" for a, b, txt in events))
subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(src), "-vf", f"ass={ass}", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "20", "-c:a", "copy", "-movflags", "+faststart", str(dst)], check=True)
print("done:", dst, f"({len(events)} captions)")
