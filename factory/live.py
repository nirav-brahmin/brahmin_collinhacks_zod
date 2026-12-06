"""Live progress dashboard: viewer/live.html (auto-refreshes). Run: python -m factory live"""
from __future__ import annotations

import html
import json
import time
from pathlib import Path

from . import config

STAGES = ["generate", "precheck", "harbor", "mutation", "accepted"]


def _j(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def snapshot() -> dict:
    runs = sorted(p for p in config.RUNS_DIR.glob("2026*") if p.is_dir())
    run = runs[-1] if runs else None
    sel = _j(run / "selection.json") if run else None
    ideas = {i["id"]: i for i in (_j(run / "ideas.json") or [])} if run else {}
    order = (sel or {}).get("chosen", []) + (sel or {}).get("backups", [])
    logs = sorted([*config.RUNS_DIR.glob("full-run-*.log"), *config.RUNS_DIR.glob("finalize*.log"),
                   *config.RUNS_DIR.glob("hard-*.log"), *config.RUNS_DIR.glob("agent-eval*.log")],
                  key=lambda p: p.stat().st_mtime)
    log_tail = logs[-1].read_text().splitlines()[-14:] if logs else []
    tasks = []
    for tid in order:
        tdir = run / "tasks" / tid
        if not tdir.exists() and not (config.TASKS_DIR / tid).exists():
            continue
        gens = sorted((tdir / "llm").glob("generate-*.response.md")) if tdir.exists() else []
        pres = sorted(tdir.glob("precheck-*/precheck.json")) if tdir.exists() else []
        last_pre = _j(pres[-1]) if pres else None
        mx = _j(config.VALIDATION_DIR / "harbor" / tid / "matrix.json")
        mu = _j(config.VALIDATION_DIR / "mutation" / f"{tid}.json")
        rejected = (config.VALIDATION_DIR / "rejected" / tid).exists()
        attempts = _j(tdir / "attempts.json") if tdir.exists() else None
        stage, state = "generate", "running"
        if last_pre:
            stage, state = ("precheck", "ok") if last_pre.get("ok") else ("precheck", "retrying")
        if last_pre and last_pre.get("ok"):
            stage, state = "harbor", "running"
        if mx:
            stage, state = ("harbor", "ok") if mx.get("ok") else ("harbor", "failed")
            if mx.get("ok"):
                stage, state = "mutation", "running"
        if mu:
            stage, state = "accepted", "ok"
        if rejected:
            state = "failed"
        if attempts and not last_pre_ok(attempts) and not mx:
            stage, state = "generate", "failed"
        tasks.append({"id": tid, "category": ideas.get(tid, {}).get("category", ""),
                      "title": ideas.get(tid, {}).get("title", tid), "stage": stage, "state": state,
                      "attempts": max(len(gens), len(pres)),
                      "feature_tests": (last_pre or {}).get("feature_tests"),
                      "nop": ((mx or {}).get("nop") or {}).get("reward"),
                      "oracle": ((mx or {}).get("oracle") or {}).get("reward"),
                      "mutants": f"{mu['killed']}/{mu['mutants']}" if mu else None})
    return {"log_name": logs[-1].name if logs else None, "run": run.name if run else None, "updated": time.strftime("%H:%M:%S"), "tasks": tasks, "log": log_tail}


def last_pre_ok(attempts: list) -> bool:
    return any(a.get("ok") for a in attempts)


def render() -> Path:
    s = snapshot()
    color = {"ok": "#3fb950", "running": "#d29922", "retrying": "#d29922", "failed": "#f85149"}
    rows = []
    for t in s["tasks"]:
        cells = []
        idx = STAGES.index(t["stage"])
        for i, st in enumerate(STAGES):
            if i < idx or (i == idx and t["state"] == "ok"):
                c, label = color["ok"], "done"
            elif i == idx:
                c, label = color[t["state"]], t["state"]
            else:
                c, label = "transparent", ""
            cells.append(f'<td><span class="pill" style="border-color:{c};color:{c}">{label}</span></td>')
        rows.append(
            f"<tr><td><b>{html.escape(t['title'])}</b><div class='m'>{html.escape(t['id'])} · {html.escape(t['category'])}</div></td>"
            + "".join(cells)
            + f"<td class='n'>{t['attempts']}</td><td class='n'>{t['feature_tests'] or '–'}</td>"
            f"<td class='n'>{'–' if t['nop'] is None else t['nop']}</td><td class='n'>{'–' if t['oracle'] is None else t['oracle']}</td>"
            f"<td class='n'>{t['mutants'] or '–'}</td></tr>")
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="10">
<title>Task Factory: live</title><style>
:root{{color-scheme:dark light}}body{{margin:0;padding:28px 32px;font:14px/1.5 ui-sans-serif,system-ui,-apple-system,sans-serif;background:#0f1115;color:#e6e8ee}}
h1{{font-size:20px;margin:0}}.m{{color:#9aa3b2;font-size:12px}}table{{border-collapse:collapse;width:100%;margin-top:18px}}
th,td{{padding:10px;border-bottom:1px solid #262b36;text-align:left}}th{{color:#9aa3b2;font-weight:500;font-size:12px}}
.pill{{border:1px solid;border-radius:999px;padding:2px 10px;font-size:12px}}.n{{font-variant-numeric:tabular-nums}}
.explain{{background:#171a21;border:1px solid #262b36;border-left:3px solid #7aa2f7;border-radius:8px;padding:12px 14px;margin:14px 0 8px;max-width:980px;color:#c9cfdb}}
pre{{background:#171a21;border:1px solid #262b36;border-radius:8px;padding:12px;font:12px/1.5 ui-monospace,Menlo,monospace;white-space:pre-wrap;margin-top:20px}}
</style></head><body><h1>Brahmin Task Factory: live run</h1><div class="m">showing log: {html.escape(s.get('log_name') or '-')}</div>
<div class="explain"><b>What am I looking at?</b> A machine that writes <i>coding exam questions for AI</i>.
For each row it (1) invents a new feature for the real <code>zod</code> library, (2) writes the question
(<code>instruction.md</code>), the answer key (a code patch) and hidden tests, then (3) proves the question is fair:
with no code written the tests must score <b>0.0</b> (nop), with the answer key they must score <b>1.0</b> (oracle), and
deliberately broken answers must fail (mutants killed). Rows only become <b>accepted</b> when every check passes.</div>
<div class="m">run {html.escape(s['run'] or '-')} · updated {s['updated']} · refreshes every 10 s · target: nop 0.0 and oracle 1.0</div>
<table><thead><tr><th>Task</th>{''.join(f'<th>{x}</th>' for x in STAGES)}<th>Attempts</th><th>Feature tests</th><th>nop</th><th>oracle</th><th>Mutants killed</th></tr></thead>
<tbody>{''.join(rows) or '<tr><td colspan=11 class=m>waiting for ideation…</td></tr>'}</tbody></table>
<pre>{html.escape(chr(10).join(s['log']))}</pre></body></html>"""
    out = config.ROOT / "viewer" / "live.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page)
    return out


def loop(interval: int = 5) -> None:
    while True:
        render()
        time.sleep(interval)
