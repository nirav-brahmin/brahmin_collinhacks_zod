"""Run the official validation matrix with Harbor 0.25 and parse rewards.

  harbor run -p <task> -a nop    -k 1 -o <out> --no-delete -y   -> expect 0.0
  harbor run -p <task> -a oracle -k 1 -o <out> --no-delete -y   -> expect 1.0
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import config


def _harbor() -> str:
    exe = Path(sys.executable).parent / "harbor"
    return str(exe) if exe.exists() else (shutil.which("harbor") or "harbor")


def _find_reward(job_dir: Path) -> tuple[float | None, Path | None]:
    """Locate reward.txt / reward.json written by the verifier inside the job output."""
    for name in ("reward.json", "rewards.json", "reward.txt"):
        for p in sorted(job_dir.rglob(name)):
            try:
                if p.suffix == ".txt":
                    return float(p.read_text().strip()), p
                data = json.loads(p.read_text())
                if isinstance(data, dict):
                    v = data.get("reward", next(iter(data.values()), None))
                    return (float(v) if v is not None else None), p
                return float(data), p
            except Exception:
                continue
    # fall back to Harbor's result.json
    for p in sorted(job_dir.rglob("result.json")):
        try:
            data = json.loads(p.read_text())
            vr = (data.get("verifier_result") or {}).get("rewards") or {}
            if "reward" in vr:
                return float(vr["reward"]), p
        except Exception:
            continue
    return None, None


def run_agent(task_dir: Path, agent: str, out_root: Path, timeout: int = 3600) -> dict:
    job_name = f"{task_dir.name}-{agent}-{time.strftime('%Y%m%d-%H%M%S')}"
    out_root.mkdir(parents=True, exist_ok=True)
    cmd = [_harbor(), "run", "-p", str(task_dir), "-a", agent, "-k", "1",
           "-o", str(out_root), "--job-name", job_name, "--no-delete", "-y"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    job_dir = out_root / job_name
    (out_root / f"{job_name}.cli.log").write_text(
        "$ " + " ".join(cmd) + f"\n\n[exit {r.returncode}]\n{r.stdout}\n{r.stderr}")
    reward, src = _find_reward(job_dir)
    return {"agent": agent, "reward": reward, "exit": r.returncode, "seconds": round(time.time() - t0, 1),
            "job_dir": str(job_dir), "reward_file": str(src) if src else None, "command": " ".join(cmd)}


def validate(task_dir: Path, out_root: Path | None = None) -> dict:
    out_root = out_root or (config.VALIDATION_DIR / "harbor" / task_dir.name)
    nop = run_agent(task_dir, "nop", out_root)
    oracle = run_agent(task_dir, "oracle", out_root)
    ok = nop["reward"] == 0.0 and oracle["reward"] == 1.0
    res = {"task": task_dir.name, "nop": nop, "oracle": oracle, "ok": ok}
    (out_root / "matrix.json").write_text(json.dumps(res, indent=2))
    return res


if __name__ == "__main__":
    print(json.dumps(validate(Path(sys.argv[1]).resolve()), indent=2))
