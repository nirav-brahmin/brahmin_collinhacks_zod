"""Real-agent evaluation: let an AI coding agent attempt a generated task and grade it.

The agent (headless Claude Code with file tools, no shell) gets ONLY instruction.md and a clean zod checkout at
base_commit. Its diff is graded with the task's own hidden tests + grader in Docker (--network none), i.e. the
same reward Harbor computes. This measures whether tasks discriminate between models (not trivially solved).

  python -m factory solve tasks/<id> --model claude-haiku-5-5
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import config, precheck

AGENT_SYSTEM = ("You are a software engineer working in a git checkout of the zod TypeScript library. Implement the "
                "requested feature by editing files under packages/. Do not edit or add test files. You cannot run "
                "commands; read the code carefully and make complete, type-correct changes. When finished, reply DONE.")


def _isolated_checkout() -> Path:
    """Plain copy of zod at base_commit in a temp dir OUTSIDE this repo (no worktree link back to it)."""
    td = Path(tempfile.mkdtemp(prefix="zod-agent-"))
    arch = subprocess.run(["git", "archive", "--format=tar", config.BASE_COMMIT], cwd=config.WORKSPACE,
                          capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(td)], input=arch, check=True)
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                ["git", "-c", "user.email=a@b", "-c", "user.name=agent", "commit", "-q", "-m", "base"]):
        subprocess.run(cmd, cwd=td, check=True, capture_output=True)
    return td


# the agent may only see its own checkout: no user/project settings or CLAUDE.md, and every path under the
# user's home (where this repo, its solutions and hidden tests live) is denied
_DENY = json.dumps({"permissions": {"deny": [f"{t}(/{Path.home()}/**)" for t in ("Read", "Glob", "Grep", "Edit", "Write")]}})


def attempt(task_dir: Path, model: str, effort: str = "medium", timeout: int = 1800, sample: str | None = None) -> dict:
    out = config.VALIDATION_DIR / "agent-eval" / task_dir.name / model
    if sample:
        out = out / "samples" / sample
    out.mkdir(parents=True, exist_ok=True)
    for stale in ("result.json", "agent.patch", "agent.json", "vitest.json"):
        (out / stale).unlink(missing_ok=True)
    instruction = (task_dir / "instruction.md").read_text()
    res = {"task": task_dir.name, "model": model, "effort": effort, "isolated": True}
    wt = _isolated_checkout()
    try:
        t0 = time.time()
        cmd = [shutil.which("claude") or "claude", "-p", "--output-format", "json", "--no-session-persistence",
               "--model", model, "--effort", effort, "--tools", "Read,Edit,Write,Glob,Grep",
               "--permission-mode", "acceptEdits", "--setting-sources", "", "--settings", _DENY,
               "--append-system-prompt", AGENT_SYSTEM]
        try:
            r = subprocess.run(cmd, input=instruction, capture_output=True, text=True, cwd=wt, timeout=timeout)
            (out / "agent.json").write_text(r.stdout or r.stderr)
            try:
                meta = json.loads(r.stdout)
            except Exception:
                meta = {"is_error": True, "result": (r.stderr or r.stdout)[-500:]}
            if r.returncode != 0 or meta.get("is_error"):
                res.update(reward=None, status="error", note=f"agent run failed: {str(meta.get('result'))[:300]}")
                return res
            res["permission_denials"] = len(meta.get("permission_denials") or [])
        except subprocess.TimeoutExpired:
            res["note"] = f"agent timed out after {timeout}s; grading partial diff"
        res["agent_seconds"] = round(time.time() - t0, 1)
        subprocess.run(["git", "add", "-A", "-N", "."], cwd=wt, capture_output=True)
        diff = subprocess.run(["git", "diff", "--no-color", "--", "packages", ":(exclude)**/*.test.ts"],
                              cwd=wt, capture_output=True, text=True).stdout
        (out / "agent.patch").write_text(diff)
        res["patch_lines"] = diff.count("\n")
        files_root = task_dir / "tests" / "files"
        files = {str(p.relative_to(files_root)): p.read_text() for p in files_root.rglob("*") if p.is_file()}
        f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text())
        p2p = json.loads((task_dir / "tests" / "pass_to_pass.json").read_text())
        if not diff.strip():
            res.update(reward=0.0, status="graded", note="agent produced no changes")
        else:
            try:
                precheck._docker_vitest(out / "vitest.json", diff, files)
                st = precheck.results(out / "vitest.json")
                p2p_fail = [t for t in p2p if not st.get(t, False)]
                f2p_pass = [t for t in f2p if st.get(t, False)]
                res.update(reward=0.0 if p2p_fail else round(len(f2p_pass) / len(f2p), 4), status="graded",
                           f2p_passed=len(f2p_pass), f2p_total=len(f2p), regressions=len(p2p_fail),
                           failed_feature_tests=[t.split("::", 1)[1] for t in f2p if t not in f2p_pass])
            except precheck.BuildFailed as e:
                res.update(reward=0.0, status="graded", note=f"agent patch does not build: {str(e)[:300]}")
            except precheck.ApplyFailed as e:
                res.update(reward=0.0, status="graded", note=f"agent patch does not apply: {str(e)[:300]}")
        return res
    finally:
        (out / "result.json").write_text(json.dumps(res, indent=2))
        shutil.rmtree(wt, ignore_errors=True)


def sample(task_dir: Path, model: str, k: int = 3, effort: str = "medium") -> dict:
    """k independent isolated attempts; records mean reward and solve rate (pass@1 estimate)."""
    runs = [attempt(task_dir, model, effort, sample=f"s{i + 1}") for i in range(k)]
    graded = [r for r in runs if r.get("status") == "graded"]
    rewards = [r["reward"] for r in graded]
    summ = {"task": task_dir.name, "model": model, "samples": k, "graded": len(graded),
            "rewards": rewards, "mean_reward": round(sum(rewards) / len(rewards), 3) if rewards else None,
            "solve_rate": round(sum(r == 1.0 for r in rewards) / len(rewards), 3) if rewards else None,
            "errors": [r.get("note") for r in runs if r.get("status") != "graded"]}
    out = config.VALIDATION_DIR / "agent-eval" / task_dir.name / model / "samples.json"
    out.write_text(json.dumps(summ, indent=2))
    return summ


def regrade(result_path: Path) -> dict:
    """Re-grade a saved agent patch with the current grader (no new agent run)."""
    res = json.loads(result_path.read_text())
    out = result_path.parent
    task_dir = config.TASKS_DIR / res["task"]
    diff = (out / "agent.patch").read_text() if (out / "agent.patch").exists() else ""
    if res.get("status") != "graded" or not diff.strip():
        return res
    files_root = task_dir / "tests" / "files"
    files = {str(p.relative_to(files_root)): p.read_text() for p in files_root.rglob("*") if p.is_file()}
    f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text())
    p2p = json.loads((task_dir / "tests" / "pass_to_pass.json").read_text())
    prev = {k: res.get(k) for k in ("reward", "note")}
    for k in ("note", "f2p_passed", "f2p_total", "regressions", "failed_feature_tests"):
        res.pop(k, None)
    try:
        precheck._docker_vitest(out / "vitest.json", diff, files)
        st = precheck.results(out / "vitest.json")
        p2p_fail = [t for t in p2p if not st.get(t, False)]
        f2p_pass = [t for t in f2p if st.get(t, False)]
        res.update(reward=0.0 if p2p_fail else round(len(f2p_pass) / len(f2p), 4), f2p_passed=len(f2p_pass),
                   f2p_total=len(f2p), regressions=len(p2p_fail),
                   failed_feature_tests=[t.split("::", 1)[1] for t in f2p if t not in f2p_pass])
    except precheck.BuildFailed as e:
        res.update(reward=0.0, note=f"agent patch does not build: {str(e)[:300]}")
    except precheck.ApplyFailed as e:
        res.update(reward=0.0, note=f"agent patch does not apply: {str(e)[:300]}")
    res["regraded_from"] = prev
    result_path.write_text(json.dumps(res, indent=2))
    return res


def refresh_samples(model_dir: Path) -> None:
    runs = [json.loads(p.read_text()) for p in sorted(model_dir.glob("samples/s*/result.json"))]
    if not runs:
        return
    graded = [r for r in runs if r.get("status") == "graded"]
    rewards = [r["reward"] for r in graded]
    summ = json.loads((model_dir / "samples.json").read_text())
    summ.update(rewards=rewards, graded=len(graded),
                mean_reward=round(sum(rewards) / len(rewards), 3) if rewards else None,
                solve_rate=round(sum(r == 1.0 for r in rewards) / len(rewards), 3) if rewards else None)
    (model_dir / "samples.json").write_text(json.dumps(summ, indent=2))
