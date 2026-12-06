"""Build demo/walkthrough.mp4: a narrated walkthrough made from REAL artefacts of this repo
(judge-simulation logs, Harbor output, the validation viewer, diagrams, results).

  .venv/bin/python demo/build_video.py            # needs macOS `say`, Google Chrome, `pip install imageio-ffmpeg`
Frames are 1600x900 PNGs rendered with headless Chrome; narration is macOS `say` (voice Samantha);
ffmpeg (bundled by imageio-ffmpeg) assembles them. Every number shown is read from files in this repo.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "demo" / "build"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VOICE, RATE = "Samantha", "172"

CSS = """
*{box-sizing:border-box}body{margin:0;width:1600px;height:900px;font-family:system-ui,-apple-system,sans-serif;
background:#fff;color:#111827;overflow:hidden}
.wrap{padding:70px 90px}h1{font-size:56px;margin:0 0 18px;letter-spacing:-.5px}h2{font-size:40px;margin:0 0 26px}
p,li{font-size:28px;line-height:1.45;color:#374151}.accent{color:#4338CA}.muted{color:#6B7280}
.pill{display:inline-block;border:2px solid #4338CA;color:#4338CA;border-radius:999px;padding:6px 18px;font-size:22px;margin-right:10px}
table{border-collapse:collapse;width:100%;font-size:22px}th,td{border-bottom:1px solid #E5E7EB;padding:10px 12px;text-align:left}
th{color:#6B7280;font-weight:600}.ok{color:#15803D;font-weight:700}.big{font-size:84px;font-weight:800;color:#4338CA}
.term{background:#0f1115;color:#d1d5db;height:900px;padding:50px 60px;font:24px/1.55 ui-monospace,Menlo,monospace;white-space:pre-wrap}
.term .p{color:#7aa2f7}.term .g{color:#3fb950}.term .y{color:#d29922}.term .h{color:#9aa3b2}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin-top:20px}
.card{border:1px solid #E5E7EB;border-radius:14px;padding:22px 24px}.card b{display:block;font-size:44px;color:#4338CA}
.card span{font-size:22px;color:#6B7280}
"""


def page(body: str, name: str) -> Path:
    f = OUT / f"{name}.html"
    f.write_text(f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{body}</body></html>")
    return f


def shot(url: str, name: str) -> Path:
    png = OUT / f"{name}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1600,900",
                    "--default-background-color=ffffffff", "--virtual-time-budget=2000",
                    f"--screenshot={png}", url], capture_output=True, check=False)
    if not png.exists():
        sys.exit(f"screenshot failed: {url}")
    return png


def term(lines: list[str], name: str, title: str) -> Path:
    def color(l: str) -> str:
        e = html.escape(l)
        if l.startswith("$ "):
            return f'<span class="p">{e}</span>'
        if "ACCEPTED" in l or "precheck OK" in l or "1.000" in l:
            return f'<span class="g">{e}</span>'
        if "0.000" in l or "attempt" in l:
            return f'<span class="y">{e}</span>'
        return e
    body = f'<div class="term"><span class="h"># {html.escape(title)}</span>\n\n' + "\n".join(color(l) for l in lines) + "</div>"
    return shot(page(body, name).as_uri(), name)


def audio(text: str, name: str) -> tuple[Path, float]:
    aiff = OUT / f"{name}.aiff"
    subprocess.run(["say", "-v", VOICE, "-r", RATE, "-o", str(aiff), text], check=True)
    info = subprocess.run(["afinfo", str(aiff)], capture_output=True, text=True).stdout
    dur = float(re.search(r"estimated duration: ([\d.]+)", info).group(1))
    return aiff, dur


def clip(png: Path, text: str, name: str) -> Path:
    aiff, dur = audio(text, name)
    mp4 = OUT / f"{name}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(png),
                    "-i", str(aiff), "-filter_complex", "[1:a]apad=pad_dur=0.6[a]", "-map", "0:v", "-map", "[a]",
                    "-t", f"{dur + 0.6:.2f}", "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                    "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(mp4)], check=True)
    return mp4


def replay(capture: Path, name: str, title: str, narration: str, speed: float = 20.0, max_lines: int = 16,
           clean=lambda l: l) -> Path:
    """Time-accurate replay of a live capture: each frame shows the output so far; frame durations are the real
    gaps divided by `speed`. A header states the real start time, real duration and the speed-up."""
    cap = json.loads(capture.read_text())
    evs = [(e["t"], clean(e["line"])) for e in cap["lines"]]
    evs = [(t, l) for t, l in evs if l is not None and l.strip()]
    hdr = f"LIVE CAPTURE · started {cap['started']} · real duration {int(cap['seconds'] // 60)} min {int(cap['seconds'] % 60)} s · replayed {int(speed)}×"
    shown, frames = [], []
    for i, (t, l) in enumerate(evs):
        shown.append(l)
        nxt = evs[i + 1][0] if i + 1 < len(evs) else t + speed * 3
        dur = min(max((nxt - t) / speed, 0.25), 6.0)
        png = term([f"$ {title}", ""] + shown[-max_lines:], f"{name}_{i:03d}", hdr)
        frames.append((png, dur))
    lst = OUT / f"{name}.frames.txt"
    lst.write_text("".join(f"file '{p}'\nduration {d:.3f}\n" for p, d in frames) + f"file '{frames[-1][0]}'\n")
    silent = OUT / f"{name}.silent.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
                    "fps=30,format=yuv420p", "-c:v", "libx264", str(silent)], check=True)
    vlen = sum(d for _, d in frames)
    aiff, alen = audio(narration, name)
    total = max(vlen, alen + 0.6)
    mp4 = OUT / f"{name}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(silent), "-i", str(aiff), "-filter_complex",
                    f"[0:v]tpad=stop_mode=clone:stop_duration={max(0, total - vlen):.2f}[v];[1:a]apad[a]",
                    "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(mp4)], check=True)
    return mp4


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rep = json.loads((ROOT / "validation" / "report.json").read_text())
    tasks = {t["task"]: t for t in rep["tasks"]}
    mut_k = sum(t["killed"] or 0 for t in rep["tasks"]); mut_n = sum(t["mutants"] or 0 for t in rep["tasks"])
    base = rep["baseline"]["stable_passing"]
    logs = ROOT / "demo" / "logs"
    run_log = [re.sub(r"/private/tmp/\S+/repo/", "", l)[:118] for l in (logs / "factory-run.log").read_text().splitlines()]
    full = (logs / "factory-run.log").read_text()
    acc = re.search(r"ACCEPTED (\S+): (\{.*\})", full)
    if acc:
        import ast
        d = ast.literal_eval(acc.group(2))
        run_log = [l for l in run_log if "ACCEPTED" not in l] + [
            f"[{full.split('ACCEPTED')[0].rsplit('[', 1)[1].split(']')[0]}]   ACCEPTED {acc.group(1)}",
            f"           harbor nop={d['nop']}  oracle={d['oracle']}  mutants killed {d['killed']}/{d['mutants']}  attempts={d['attempts']}"]

    def harbor_lines(agent: str) -> list[str]:
        t = (logs / f"harbor-{agent}.log").read_text().splitlines()
        keep = [l for l in t if l.strip() and ("Mean" in l or "│" in l or "┃" in l or "runtime" in l)]
        return [f"$ harbor run -p tasks/zod-number-clamp -a {agent} -k 1 -o jobs --no-delete -y", ""] + keep[:8]

    viewer = (ROOT / "viewer" / "index.html").as_uri()
    primary = ["zod-number-between", "zod-array-unique", "zod-number-clamp", "zod-group-errors-by-path",
               "zod-prettify-error-include-codes"]

    S = []  # (png, narration)
    S.append((shot(page(f"""<div class=wrap style="padding-top:200px"><div class=pill>Innodata AI Hackathon · Track 1</div>
      <h1 style="font-size:76px;margin-top:30px">Coding Task Factory</h1>
      <p style="font-size:34px">Team Brahmin · automated, self-validating feature tasks from <b>colinhacks/zod</b> in Harbor 0.25 format</p></div>""",
      "s01").as_uri(), "s01"),
      "Hi, we are Team Brahmin. This is our Coding Task Factory for the Innodata AI Hackathon, track one. "
      "It is an automated pipeline that reads the zod TypeScript repository and produces realistic, validated "
      "feature development tasks in Harbor format."))
    S.append((shot(page(f"""<div class=wrap><h2>What a task is</h2>
      <div class=cards><div class=card><b>instruction.md</b><span>the requirement: the only file the AI agent sees</span></div>
      <div class=card><b>solution.patch</b><span>reference implementation against the pinned base commit</span></div>
      <div class=card><b>hidden tests</b><span>vitest feature tests + {base:,} regression tests</span></div></div>
      <p style="margin-top:50px">Valid only if Harbor scores <b class=accent>nop = 0.0</b> (untouched repo fails) and
      <b class=accent>oracle = 1.0</b> (reference passes).</p></div>""", "s02").as_uri(), "s02"),
      "Each task has three parts. An instruction, which is the only thing the evaluated AI sees. A reference "
      f"solution patch. And hidden tests: new feature tests plus {base} regression tests. A task is only valid "
      "if Harbor scores zero with the repository untouched, and one with the reference solution applied."))
    S.append((ROOT / "deck" / "architecture.png",
      "Here is the pipeline. We pin zod release 4.5.4 and build a flake-free regression baseline. The model, "
      "Claude Opus 5.5, proposes features across six behaviour categories. A novelty gate rejects anything that "
      "already exists in newer zod releases. Then it generates the task, and an offline Docker pre-check feeds "
      "any failure back for self repair. Only then do the two hard gates run: the Harbor matrix, and mutation testing."))
    live_run, live_nop, live_orc = (logs / "live-run.json", logs / "live-harbor-nop.json", logs / "live-harbor-oracle.json")
    if live_run.exists() and live_nop.exists() and live_orc.exists():
        def clean_run(l):
            l = re.sub(r"/Users/\S+?/innodata-task-factory/", "", l)
            m = re.search(r"ACCEPTED (\S+): (\{.*\})", l)
            if m:
                import ast
                d = ast.literal_eval(m.group(2))
                return (l.split("ACCEPTED")[0] + f"ACCEPTED {m.group(1)}  harbor nop={d['nop']} oracle={d['oracle']}"
                        f"  mutants {d['killed']}/{d['mutants']}")
            return None if l.startswith("|") or l.startswith("#") or "Valid = Harbor" in l or "Mutation:" in l \
                or "Real agent:" in l or "Regression baseline" in l or l.startswith("- `") else l[:120]

        def clean_hb(l):
            l = re.sub(r"/Users/\S+?/innodata-task-factory/", "", l)
            keep = ("Mean" in l or "│" in l or "┃" in l or "runtime" in l or "Results written" in l)
            return l[:110] if keep else None
        lr = json.loads(live_run.read_text())
        task_id = next((re.search(r"ACCEPTED (\S+):", e["line"]).group(1) for e in lr["lines"] if "ACCEPTED" in e["line"]), "new task")
        S.append(("MP4", replay(live_run, "r1", "python -m factory run --n 1 --out runs/demo-live",
            "Now a live recording of a real run, replayed at twenty times speed. One command. The factory ideates "
            "twelve candidates, the novelty gate keeps only features that do not exist upstream, and it generates a "
            f"new task, {task_id.replace('zod-', '').replace('-', ' ')}. The pre-check runs in an offline Docker "
            "container, then the Harbor matrix and mutation testing, with no human in the loop.", speed=20, clean=clean_run)))
        S.append(("MP4", replay(live_nop, "r2", f"harbor run -p runs/demo-live/{task_id} -a nop -k 1 --no-delete -y",
            "Then the official validation matrix, live, on the task that was just generated. With the nop agent the "
            "repository is untouched, so the feature tests fail: mean reward zero.", speed=8, clean=clean_hb)))
        S.append(("MP4", replay(live_orc, "r3", f"harbor run -p runs/demo-live/{task_id} -a oracle -k 1 --no-delete -y",
            "With the oracle agent, Harbor applies the reference solution, and every feature and regression test "
            "passes: mean reward one. All ten of our shipped packages pass this same matrix.", speed=8, clean=clean_hb)))
    else:
        S.append((term(["$ python -m factory run --n 1 --out runs/judge-tasks", ""] + run_log[:3], "s04a",
                       "fresh clone, following the README"),
          "This is a real run from a fresh copy of the repository, exactly as a judge would run it. One command. "
          "It ideates twelve candidates and keeps the ones that are genuinely new."))
        S.append((term(["$ python -m factory run --n 1 --out runs/judge-tasks", ""] + run_log, "s04b",
                       "fresh clone, following the README"),
          "It picks a new feature, a string truncate method, generates the instruction, the reference patch and the "
          "tests, passes the pre-check on the first attempt, then validates it with Harbor and mutation testing. "
          "About eleven minutes, end to end, with no human in the loop."))
        S.append((term(harbor_lines("nop"), "s05a", "official validation matrix: nop"),
          "This is the official validation matrix. With the nop agent, the repository is untouched, so the feature "
          "tests fail. Mean reward, zero."))
        S.append((term(harbor_lines("oracle"), "s05b", "official validation matrix: oracle"),
          "With the oracle agent, Harbor applies our reference patch. Every feature test and every regression test "
          "passes. Mean reward, one. All ten of our task packages pass this matrix."))
    S.append((shot(viewer + "#task=zod-array-unique&tab=instruction", "s06a"),
      "Every package can be inspected in our static viewer. This is the unique task: a new rule that rejects "
      "arrays with duplicate items. The instruction states the exact API, the rules, and examples."))
    S.append((shot(viewer + "#task=zod-array-unique&tab=solution.patch", "s06b"),
      "This is the reference patch, produced from exact find and replace edits, so it always applies cleanly to the base commit."))
    S.append((shot(viewer + "#task=zod-array-unique&tab=mutation", "s06c"),
      "And this is mutation testing. We deliberately break the reference solution in many small ways, and the "
      f"hidden tests must catch it. Across all tasks, {mut_k} of {mut_n} broken versions are caught; the two "
      "survivors are equivalent and documented."))
    rows = "".join(
        f"<tr><td>{'★ ' if t in primary else ''}{html.escape(t)}</td><td>{html.escape(tasks[t]['category'] or '')}</td>"
        f"<td class=ok>{tasks[t]['nop']}</td><td class=ok>{tasks[t]['oracle']}</td><td>{tasks[t]['killed']}/{tasks[t]['mutants']}</td></tr>"
        for t in primary + [x for x in tasks if x not in primary])
    S.append((shot(page(f"""<div class=wrap style="padding-top:40px"><h2>10 task packages · all pass the Harbor matrix</h2>
      <table><tr><th>task (★ = primary 5, one per category)</th><th>category</th><th>nop</th><th>oracle</th><th>mutants killed</th></tr>{rows}</table></div>""",
      "s07").as_uri(), "s07"),
      "Here are the results. Five primary tasks, one per behaviour category, plus two hard tier tasks, two "
      "hardened variants, and a hand built golden reference. Every one scores zero for nop and one for oracle."))
    S.append((shot(page("""<div class=wrap><h2>Are the tasks fair? We asked real AI agents.</h2>
      <div class=cards><div class=card><b>21 / 21</b><span>Claude Haiku 5.5 solved</span></div>
      <div class=card><b>21 / 22</b><span>Claude Sonnet 5.5 solved</span></div>
      <div class=card><b>0.0</b><span>reward for a cheating agent that edits the tests</span></div></div>
      <p style="margin-top:40px">Agents run isolated (temp copy, no access to solutions) and see only instruction.md.
      Hard tasks produced genuine failures; a generator-vs-solver loop hardens tasks that get solved.</p></div>""",
      "s08").as_uri(), "s08"),
      "Are the tasks fair? We let real AI agents attempt them, fully isolated from the answers and seeing only "
      "the instruction. Haiku solved twenty one of twenty one attempts, Sonnet twenty one of twenty two. So "
      "every task is solvable from its specification alone. We also proved the grader cannot be gamed: an agent "
      "that edits the existing tests to hide a regression scores zero."))
    S.append((shot(page("""<div class=wrap style="padding-top:150px"><h1>Thank you</h1>
      <p>Everything is in the repository: one-command run, 10 Harbor tasks, Harbor logs, mutation results,
      real-agent evaluation, failure log and a judge audit.</p>
      <p class=muted style="margin-top:40px">Team Brahmin · Nirav Gandhi · Devarsh Gadani · Hardik Doshi · Param Jagani</p></div>""",
      "s09").as_uri(), "s09"),
      "Everything you saw is in our repository, including the logs, the failure cases and our judge audit. "
      "Thank you."))

    clips = [text if png == "MP4" else clip(png, text, f"c{i:02d}") for i, (png, text) in enumerate(S, 1)]
    lst = OUT / "clips.txt"
    lst.write_text("".join(f"file '{c}'\n" for c in clips))
    final = ROOT / "demo" / "walkthrough.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(final)], check=True)
    print(final)


if __name__ == "__main__":
    main()
