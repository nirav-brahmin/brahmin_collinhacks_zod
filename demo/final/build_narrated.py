"""Build the NARRATED demo video on macOS from the slides in this folder.

Usage (from the repo root, on the Mac):
    .venv/bin/python demo/final/build_narrated.py                 # default voice
    VOICE="Ava (Premium)" .venv/bin/python demo/final/build_narrated.py

Needs: macOS `say` + `afinfo` (built in) and imageio-ffmpeg (already in .venv; else `pip install imageio-ffmpeg`).
Better voices: System Settings > Accessibility > Spoken Content > System Voice > Manage Voices,
download e.g. "Ava (Premium)" or "Zoe (Premium)". List installed voices with: say -v '?'
Output: demo/final/Brahmin-Coding-Task-Factory-demo.mp4
"""
import json, os, pathlib, re, subprocess
import imageio_ffmpeg
HERE = pathlib.Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICE = os.environ.get("VOICE", "Samantha"); RATE = os.environ.get("RATE", "175")
B = HERE / "build"; B.mkdir(exist_ok=True)
meta = json.loads((HERE / "narration.json").read_text())
LIVE = HERE.parent / "live-recording" / "silent" / "live-recording-all-silent.mp4"
clips = []
for m in meta:
    if "video" in m:   # real live capture: narrate over the clip (no slide)
        aiff = B / "live.aiff"; mp4 = B / "live.mp4"
        subprocess.run(["say", "-v", VOICE, "-r", RATE, "-o", str(aiff), m["narration"]], check=True)
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(LIVE), "-i", str(aiff), "-filter_complex",
                        "[0:v]fps=30,scale=1920:1080,setsar=1,format=yuv420p[v];[1:a]adelay=300|300,apad[a]",
                        "-map", "[v]", "-map", "[a]", "-shortest", "-c:v", "libx264", "-preset", "veryfast",
                        "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(mp4)], check=True)
        clips.append(mp4); print("live capture clip done"); continue
    s = m["slide"]; aiff = B / f"{s}.aiff"; mp4 = B / f"{s}.mp4"
    subprocess.run(["say", "-v", VOICE, "-r", RATE, "-o", str(aiff), m["narration"]], check=True)
    info = subprocess.run(["afinfo", str(aiff)], capture_output=True, text=True).stdout
    dur = float(re.search(r"estimated duration: ([\d.]+)", info).group(1)) + 0.9
    subprocess.run([FF, "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(HERE / "png" / f"{s}.png"),
                    "-i", str(aiff), "-filter_complex", "[1:a]adelay=300|300,apad[a]", "-map", "0:v", "-map", "[a]",
                    "-t", f"{dur:.2f}", "-c:v", "libx264", "-tune", "stillimage", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(mp4)], check=True)
    clips.append(mp4); print(f"{s}: {dur:.1f}s")
lst = B / "clips.txt"; lst.write_text("".join(f"file '{c}'\n" for c in clips))
out = HERE / "Brahmin-Coding-Task-Factory-demo.mp4"
subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)], check=True)
print("done:", out)
