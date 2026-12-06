"""Entry point.

  python -m factory baseline            # build base image + stable regression baseline
  python -m factory golden              # package + validate the hand-built golden task
  python -m factory run --n 5           # full pipeline: ideate -> generate -> precheck -> package -> harbor -> mutate -> report
  python -m factory validate tasks/<id> # harbor nop/oracle matrix for one task
  python -m factory mutate tasks/<id>   # mutation testing for one task
  python -m factory report              # rebuild validation/REPORT.md
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from . import config


def workspace_lock():
    """Only one process may edit the shared zod checkout (workspace/) at a time."""
    import fcntl
    config.RUNS_DIR.mkdir(parents=True, exist_ok=True)
    fh = open(config.RUNS_DIR / ".workspace.lock", "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("another factory process (run/harden/strengthen/solve) is using workspace/; wait for it to finish")
    return fh


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def ensure_base_image() -> None:
    r = subprocess.run(["docker", "image", "inspect", config.BASE_IMAGE], capture_output=True)
    if r.returncode != 0:
        log(f"building base image {config.BASE_IMAGE} (one-time, ~5 min)")
        subprocess.run(["docker", "build", "-t", config.BASE_IMAGE, str(config.TEMPLATES)], check=True)


def cmd_baseline(a) -> None:
    from . import precheck
    ensure_base_image()
    s = precheck.build_baseline(runs=a.runs, force=a.force)
    log(f"baseline: {s['stable_passing']} stable passing tests, {len(s['quarantined'])} quarantined")


def cmd_golden(a) -> None:
    _lock = workspace_lock()  # noqa: F841
    from . import package, precheck, validate
    from .models import TaskSpec
    g = config.ROOT / "factory" / "golden_src"
    files = {str(p.relative_to(g / "files")): p.read_text() for p in (g / "files").rglob("*.ts")}
    spec = TaskSpec(id="zod-collapse-whitespace", title="Add collapseWhitespace() to string schemas",
                    category="transform_or_coercion_option",
                    summary="Add z.string().collapseWhitespace() and z.collapseWhitespace() normalizing whitespace runs.",
                    instruction_md=(g / "instruction.md").read_text(),
                    solution_patch=(g / "solution.patch").read_text(), feature_test_files=files, difficulty="easy")
    work = config.RUNS_DIR / "golden"
    v = precheck.check(spec, work)
    log(f"precheck: {json.dumps(v)[:400]}")
    if not v["ok"]:
        sys.exit("golden precheck failed")
    d = package.write_task(spec, config.TASKS_DIR / "_golden")
    log(f"packaged {d}; running harbor matrix")
    res = validate.validate(d)
    log(f"nop={res['nop']['reward']} oracle={res['oracle']['reward']} ok={res['ok']}")


def cmd_validate(a) -> None:
    from . import validate
    res = validate.validate(Path(a.task).resolve())
    print(json.dumps(res, indent=2))


def cmd_run(a) -> None:
    _lock = workspace_lock()  # noqa: F841
    from . import pipeline
    ensure_base_image()
    r = pipeline.run(n=a.n, candidates=a.candidates, max_attempts=a.max_attempts, skip_harbor=a.skip_harbor,
                     ideas_from=a.ideas, difficulty=a.difficulty, out_dir=a.out)
    if len(r["accepted"]) < a.n:
        sys.exit(1)


def cmd_mutate(a) -> None:
    _lock = workspace_lock()  # noqa: F841
    from . import mutate
    print(json.dumps(mutate.mutate_task(Path(a.task).resolve()), indent=2))


def cmd_solve(a) -> None:
    _lock = workspace_lock()  # noqa: F841
    from . import solve_eval
    if a.samples > 1:
        print(json.dumps(solve_eval.sample(Path(a.task).resolve(), a.model, a.samples, a.effort), indent=2))
    else:
        print(json.dumps(solve_eval.attempt(Path(a.task).resolve(), a.model, a.effort), indent=2))


def cmd_strengthen(a) -> None:
    _lock = workspace_lock()  # noqa: F841
    from . import strengthen
    r = strengthen.strengthen(Path(a.task).resolve())
    print(json.dumps({k: r.get(k) for k in ("task", "before", "after", "result", "equivalent_claims")}, indent=2))


def cmd_finalize(a) -> None:
    _lock = workspace_lock()  # noqa: F841
    """Refresh every task with the final templates + regression baseline, then re-run the full evidence
    (Harbor nop/oracle + mutation) so all reported numbers come from one consistent version."""
    import shutil
    from . import mutate, package, report, validate
    tasks = [d for d in sorted(config.TASKS_DIR.iterdir()) if (d / "task.toml").exists()]
    p2p = (config.BASELINE_DIR / "pass_to_pass.json").read_text()
    for d in tasks:
        package.install_harness(d)
        (d / "tests" / "pass_to_pass.json").write_text(p2p)
        old = config.VALIDATION_DIR / "harbor" / d.name
        if old.exists():
            shutil.rmtree(old)
    for d in tasks:
        res = validate.validate(d)
        log(f"{d.name}: nop={res['nop']['reward']} oracle={res['oracle']['reward']} ok={res['ok']}")
        m = mutate.mutate_task(d)
        log(f"{d.name}: mutants killed {m['killed']}/{m['mutants']} (by tests {m['killed_by_tests']})")
    print(report.build())


def cmd_harden(a) -> None:
    _lock = workspace_lock()  # noqa: F841
    from . import harden
    print(json.dumps(harden.harden(Path(a.task).resolve(), a.model, a.rounds), indent=2))


def cmd_audit(a) -> None:
    from . import audit
    t = audit.run()
    print(t.split("## All checks")[0])


def cmd_live(a) -> None:
    from . import live
    log(f"live dashboard: open {config.ROOT / 'viewer' / 'live.html'} (Ctrl+C to stop)")
    live.loop()


def cmd_report(a) -> None:
    from . import report
    print(report.build())


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="factory")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("baseline"); b.add_argument("--runs", type=int, default=3); b.add_argument("--force", action="store_true")
    b.set_defaults(f=cmd_baseline)
    sub.add_parser("golden").set_defaults(f=cmd_golden)
    r = sub.add_parser("run")
    r.add_argument("--n", type=int, default=5, help="number of NEW tasks to generate")
    r.add_argument("--out", help="output folder for accepted tasks (default: tasks/)")
    r.add_argument("--candidates", type=int, default=12)
    r.add_argument("--max-attempts", type=int, default=3)
    r.add_argument("--skip-harbor", action="store_true")
    r.add_argument("--ideas", help="reuse ideas.json from an earlier run instead of re-ideating")
    r.add_argument("--difficulty", choices=["easy", "medium", "hard"], default="medium")
    r.set_defaults(f=cmd_run)
    v = sub.add_parser("validate"); v.add_argument("task"); v.set_defaults(f=cmd_validate)
    m = sub.add_parser("mutate"); m.add_argument("task"); m.set_defaults(f=cmd_mutate)
    sub.add_parser("report").set_defaults(f=cmd_report)
    sub.add_parser("live").set_defaults(f=cmd_live)
    sub.add_parser("audit", help="check the repo against the judging criteria").set_defaults(f=cmd_audit)
    hd = sub.add_parser("harden", help="generator-vs-solver loop: harden a task until a real agent fails part of it")
    hd.add_argument("task"); hd.add_argument("--model", default="claude-haiku-5-5"); hd.add_argument("--rounds", type=int, default=2)
    hd.set_defaults(f=cmd_harden)
    st = sub.add_parser("strengthen", help="mutation-guided test strengthening for one task")
    st.add_argument("task"); st.set_defaults(f=cmd_strengthen)
    sub.add_parser("finalize", help="refresh all tasks + re-run Harbor and mutation evidence").set_defaults(f=cmd_finalize)
    sv = sub.add_parser("solve", help="let a real AI agent attempt a task and grade it")
    sv.add_argument("task"); sv.add_argument("--model", default="claude-haiku-5-5"); sv.add_argument("--effort", default="medium")
    sv.add_argument("--samples", type=int, default=1, help="independent attempts (reports mean reward / solve rate)")
    sv.set_defaults(f=cmd_solve)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
