"""Collect validation evidence into validation/REPORT.md + validation/report.json."""
from __future__ import annotations

import json
import tomllib

from . import config


def _load(p):
    return json.loads(p.read_text()) if p.exists() else None


def build() -> str:
    rows = []
    for d in sorted(config.TASKS_DIR.iterdir()):
        if not (d / "task.toml").exists():
            continue
        meta = tomllib.loads((d / "task.toml").read_text())["metadata"]
        mx = _load(config.VALIDATION_DIR / "harbor" / d.name / "matrix.json") or {}
        mu = _load(config.VALIDATION_DIR / "mutation" / f"{d.name}.json") or {}
        f2p = json.loads((d / "tests" / "fail_to_pass.json").read_text())
        p2p = json.loads((d / "tests" / "pass_to_pass.json").read_text())
        agents = {}
        ae = config.VALIDATION_DIR / "agent-eval" / d.name
        if ae.exists():
            for rj in ae.glob("*/result.json"):
                agents[rj.parent.name] = json.loads(rj.read_text()).get("reward")
            for sj in ae.glob("*/samples.json"):
                sm = json.loads(sj.read_text())
                agents[sj.parent.name] = f"{sm['mean_reward']} (mean of {sm['graded']}, solve rate {sm['solve_rate']})"
        rows.append({
            "agents": agents,
            "task": d.name, "title": meta.get("title"), "category": meta.get("category"),
            "base_commit": meta.get("base_commit"), "fail_to_pass": len(f2p), "pass_to_pass": len(p2p),
            "nop": (mx.get("nop") or {}).get("reward"), "oracle": (mx.get("oracle") or {}).get("reward"),
            "valid": mx.get("ok"), "mutants": mu.get("mutants"), "killed": mu.get("killed"),
            "kill_rate": mu.get("kill_rate"),
        })
    base = _load(config.BASELINE_DIR / "baseline.json") or {}
    out = {"base_tag": config.BASE_TAG, "base_commit": config.BASE_COMMIT, "baseline": base, "tasks": rows}
    config.VALIDATION_DIR.mkdir(exist_ok=True)
    (config.VALIDATION_DIR / "report.json").write_text(json.dumps(out, indent=2))

    def f(x):
        return "-" if x is None else x

    md = [f"# Validation report\n", '**Primary submission set (5 tasks, one per behaviour category):** `zod-number-between`, `zod-array-unique`, `zod-number-clamp`, `zod-group-errors-by-path`, `zod-prettify-error-include-codes`. **Hard-tier bonus:** `zod-object-rename-keys`, `zod-object-exclusive-keys`. **Hardened bonus** (generator-vs-solver loop): `zod-object-rename-keys-h1`, `zod-object-rename-keys-h2`. **Hand-built reference:** `_golden`.' + "\n",
          f"Base: zod `{config.BASE_TAG}` @ `{config.BASE_COMMIT}` · Harbor 0.25.0 · Docker\n",
          "| Task | Category | F2P tests | P2P tests | nop | oracle | Valid | Mutants killed | Real agent (reward) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        mk = f"{r['killed']}/{r['mutants']}" if r["mutants"] else "-"
        md.append(f"| `{r['task']}` | {f(r['category'])} | {r['fail_to_pass']} | {r['pass_to_pass']} | "
                  f"{f(r['nop'])} | {f(r['oracle'])} | {'✅' if r['valid'] else '❌'} | {mk} | "
                  + (", ".join(f"{m.replace('claude-', '')}: {v}" for m, v in sorted(r['agents'].items())) or "-") + " |")
    md.append("\nValid = Harbor nop reward 0.0 AND oracle reward 1.0 (official validation matrix).")
    md.append("Mutation: deterministic operators applied to the reference patch; killed = feature-test reward < 1.0.")
    md.append("Real agent: headless Claude Code (file tools only, no shell) given ONLY instruction.md at the base commit; "
              "its diff is graded with the task's hidden tests + grader (`python -m factory solve`).")
    if base:
        md.append(f"\nRegression baseline: {base.get('stable_passing')} stable test ids "
                  f"({base.get('method')}); {len(base.get('quarantined', []))} quarantined as flaky:")
        md += [f"- `{q}`" for q in base.get("quarantined", [])]
    text = "\n".join(md) + "\n"
    (config.VALIDATION_DIR / "REPORT.md").write_text(text)
    from . import viewer
    viewer.render(out)
    return text
