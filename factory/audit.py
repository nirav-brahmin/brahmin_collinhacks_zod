"""Judge audit: check the repo against the official guide + the 5 judging criteria.

  python -m factory audit      -> validation/JUDGE_AUDIT.md
Each check is PASS / FAIL / WARN with the evidence path, grouped by judging criterion (weights from the event page).
"""
from __future__ import annotations

import json
import re
import tomllib

from . import config

CRITERIA = [
    ("Working implementation", 25), ("Accuracy & validation", 25), ("Meaningful variation", 20),
    ("Originality & engineering", 15), ("Practical impact & clarity", 15), ("Rules compliance", 0),
]


def _tasks():
    return [d for d in sorted(config.TASKS_DIR.iterdir()) if (d / "task.toml").exists()]


def run() -> str:
    R = config.ROOT
    checks: list[tuple[str, str, str, str]] = []  # criterion, status, check, evidence

    def add(c, ok, name, ev, warn=False):
        checks.append((c, "PASS" if ok else ("WARN" if warn else "FAIL"), name, ev))

    tasks = _tasks()
    variants = [d for d in tasks if re.search(r"-h\d+$", d.name)]
    gen = [d for d in tasks if not d.name.startswith("_") and d not in variants]
    metas = {d.name: tomllib.loads((d / "task.toml").read_text()) for d in tasks}

    # ---- rules compliance (official guide)
    c = "Rules compliance"
    add(c, len(gen) >= 5, f"at least 5 generated task packages ({len(gen)} + {len(variants)} hardened variants)", "tasks/")
    for d in tasks:
        m = metas[d.name]["metadata"]
        parts = [(d / "instruction.md").exists(), (d / "solution" / "solution.patch").exists(),
                 (d / "solution" / "solve.sh").exists(), (d / "tests" / "test.sh").exists(),
                 (d / "tests" / "fail_to_pass.json").exists(), (d / "tests" / "pass_to_pass.json").exists(),
                 (d / "environment" / "Dockerfile").exists()]
        add(c, all(parts), f"{d.name}: all 5 Harbor parts present", str(d.relative_to(R)))
        add(c, bool(re.fullmatch(r"[0-9a-f]{40}", m.get("base_commit", ""))), f"{d.name}: 40-char base_commit", "task.toml")
        add(c, m.get("repo") == config.REPO_URL, f"{d.name}: repo is a compulsory repo (zod)", "task.toml")
        add(c, bool(m.get("license")), f"{d.name}: license recorded", "task.toml")
        df = (d / "environment" / "Dockerfile").read_text()
        add(c, config.BASE_COMMIT in df, f"{d.name}: Dockerfile builds the recorded base commit", "environment/Dockerfile")
        cat = m.get("category", "")
        add(c, "bug" not in cat and "fix" not in d.name, f"{d.name}: not a bug-fix task", "task.toml")
    tech = (R / "TECHNICAL.md").read_text() if (R / "TECHNICAL.md").exists() else ""
    add(c, "Claude Code" in tech and "Opus" in tech, "all AI tools/models declared", "TECHNICAL.md §6")
    gi = (R / ".gitignore").read_text() if (R / ".gitignore").exists() else ""
    add(c, ".env" in gi, ".env (keys) gitignored", ".gitignore")

    # ---- accuracy & validation
    c = "Accuracy & validation"
    for d in tasks:
        mx = config.VALIDATION_DIR / "harbor" / d.name / "matrix.json"
        j = json.loads(mx.read_text()) if mx.exists() else {}
        add(c, j.get("ok") is True, f"{d.name}: Harbor nop=0.0 & oracle=1.0 "
            f"(nop={(j.get('nop') or {}).get('reward')}, oracle={(j.get('oracle') or {}).get('reward')})",
            f"validation/harbor/{d.name}/")
        p2p = json.loads((d / "tests" / "pass_to_pass.json").read_text())
        base = json.loads((config.BASELINE_DIR / "pass_to_pass.json").read_text())
        add(c, p2p == base, f"{d.name}: regression list = final baseline ({len(p2p)})", "tests/pass_to_pass.json")
    add(c, (config.VALIDATION_DIR / "REPORT.md").exists(), "validation report present", "validation/REPORT.md")
    add(c, (config.VALIDATION_DIR / "FAILURES.md").exists(), "failure cases + manual fixes documented", "validation/FAILURES.md")
    add(c, (config.VALIDATION_DIR / "ANTI_TAMPER.md").exists(), "verifier anti-tamper evidence", "validation/ANTI_TAMPER.md")

    # ---- variation
    c = "Meaningful variation"
    cats = [metas[d.name]["metadata"].get("category") for d in gen]
    add(c, len(set(cats)) >= min(5, len(gen)), f"distinct categories: {len(set(cats))}/{len(gen)}", "task.toml")
    hosts = [re.findall(r"^diff --git a/(\S+)", (d / "solution" / "solution.patch").read_text(), re.M) for d in gen]
    add(c, len({tuple(sorted(h)) for h in hosts}) >= min(4, len(gen)), "tasks touch different file sets",
        "solution.patch", warn=True)

    # ---- originality & engineering
    c = "Originality & engineering"
    for d in tasks:
        mu = config.VALIDATION_DIR / "mutation" / f"{d.name}.json"
        j = json.loads(mu.read_text()) if mu.exists() else {}
        kr = j.get("kill_rate")
        kt = j.get("killed_by_tests")
        add(c, kr is not None and kr >= 0.8 and (kt or 0) >= 0.5 * (j.get("mutants") or 1),
            f"{d.name}: mutation kill rate {kr} ({kt} of {j.get('mutants')} by tests, {j.get('invalid_mutants', 0)} invalid)",
            f"validation/mutation/{d.name}.json", warn=kr is not None)
    ae = list((config.VALIDATION_DIR / "agent-eval").glob("*/*/result.json")) if (config.VALIDATION_DIR / "agent-eval").exists() else []
    iso = [p for p in ae if json.loads(p.read_text()).get("isolated")]
    add(c, len(iso) >= len(gen), f"isolated real-agent evaluations: {len(iso)} (of {len(ae)})", "validation/agent-eval/", warn=True)
    add(c, (R / "tests" / "test_factory.py").exists(), "pipeline unit tests", "tests/test_factory.py")
    add(c, (R / "factory" / "strengthen.py").exists(), "mutation-guided test strengthening", "factory/strengthen.py")

    # ---- working implementation
    c = "Working implementation"
    readme = (R / "README.md").read_text() if (R / "README.md").exists() else ""
    add(c, "python -m factory run" in readme, "one-command run documented", "README.md")
    add(c, "harbor run" in readme and "-a nop" in readme and "-a oracle" in readme, "validation commands documented", "README.md")
    add(c, (R / "pyproject.toml").exists(), "dependencies declared", "pyproject.toml")
    add(c, (R / ".env.example").exists(), ".env.example present", ".env.example")
    js = config.VALIDATION_DIR / "JUDGE_SIM.md"
    add(c, js.exists(), "fresh-clone judge simulation recorded", "validation/JUDGE_SIM.md", warn=True)

    # ---- clarity
    c = "Practical impact & clarity"
    for f in ("README.md", "TECHNICAL.md", "docs/architecture.md", "viewer/index.html", "demo/script.md", "deck/content.md"):
        add(c, (R / f).exists(), f"{f} present", f)
    kw = ["Harbor", "nop", "oracle", "mutation", "base commit", "zod"]
    add(c, all(k.lower() in readme[:3000].lower() for k in kw), "key judging keywords in README intro", "README.md")
    st = (R / "docs" / "submission-text.md").read_text() if (R / "docs" / "submission-text.md").exists() else ""
    lens = [len(b.strip()) for _, b in re.findall(r"## (.*?)\n(.*?)(?=\n## |\Z)", st, re.S)]
    add(c, lens and all(n <= 1024 for n in lens), f"form texts within 1024 chars {lens}", "docs/submission-text.md")

    # ---- score card
    lines = ["# Judge audit", "", "| Criterion | Weight | Pass | Warn | Fail |", "|---|---|---|---|---|"]
    for name, w in CRITERIA:
        rows = [x for x in checks if x[0] == name]
        lines.append(f"| {name} | {w}% | {sum(r[1] == 'PASS' for r in rows)} | {sum(r[1] == 'WARN' for r in rows)} | "
                     f"{sum(r[1] == 'FAIL' for r in rows)} |")
    lines += ["", "## Not passing", ""]
    bad = [x for x in checks if x[1] != "PASS"]
    lines += [f"- **{s}** [{c}] {n} — `{e}`" for c, s, n, e in bad] or ["- none"]
    lines += ["", "## All checks", "", "| Criterion | Status | Check | Evidence |", "|---|---|---|---|"]
    lines += [f"| {c} | {s} | {n} | `{e}` |" for c, s, n, e in checks]
    text = "\n".join(lines) + "\n"
    (config.VALIDATION_DIR / "JUDGE_AUDIT.md").write_text(text)
    return text
