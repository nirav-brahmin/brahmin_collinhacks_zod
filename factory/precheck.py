"""Fast local loop (before Harbor): run vitest in the base image, with and without the patch.

Also builds the regression baseline: pass_to_pass = tests that passed in every one of
N clean baseline runs (flaky / timing-sensitive tests are quarantined and logged).
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import config
from .templates import grade  # same grader Harbor runs, so precheck == verifier logic


class ContainerError(RuntimeError):
    """Infrastructure failure (docker, timeout): NOT evidence about the patch."""


class ApplyFailed(RuntimeError):
    pass


class BuildFailed(RuntimeError):
    pass


def _docker_vitest(out_json: Path, patch: str | None, files: dict[str, str] | None,
                   only_files: list[str] | None = None, timeout: int = 1200) -> int:
    """Run vitest inside the base image (no network). Returns the vitest exit code."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "files").mkdir()
        for rel, content in (files or {}).items():
            p = td / "files" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
        (td / "solution.patch").write_text(patch or "")
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.unlink(missing_ok=True)  # never read a previous run's report
        (out_json.parent / "r.json").unlink(missing_ok=True)
        targets = " ".join(only_files or [])
        script = (
            "set -e; cd /app/zod; "
            + ("git apply --whitespace=nowarn /w/solution.patch || exit 96; " if patch else "")
            + "cp -r /w/files/. /app/zod/; "
            + "(cd packages/zod && pnpm exec zshy --project tsconfig.build.json && pnpm exec tsx ../../scripts/write-stub-package-jsons.ts) >/tmp/build.log 2>&1 || { tail -40 /tmp/build.log; exit 97; }; "
            + f"pnpm exec vitest run {targets} --reporter=json --outputFile=/out/r.json >/tmp/v.log 2>&1 || true; "
            + "test -f /out/r.json || { tail -60 /tmp/v.log; exit 98; }"
        )
        name = f"factory-{out_json.parent.name}-{abs(hash(str(out_json))) % 10**8}"
        try:
            r = subprocess.run(
            ["docker", "run", "--rm", "--name", name, "--network", "none",
             "-v", f"{td}:/w:ro", "-v", f"{out_json.parent}:/out",
             config.BASE_IMAGE, "bash", "-c", script],
            capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired as e:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            raise ContainerError(f"container timed out after {timeout}s") from e
        produced = out_json.parent / "r.json"
        if produced.exists():
            produced.replace(out_json)
        detail = f"{r.stdout[-4000:]}{r.stderr[-2000:]}"
        if r.returncode == 96:
            raise ApplyFailed(f"patch does not apply:\n{detail}")
        if r.returncode == 97:
            raise BuildFailed(f"build failed:\n{detail}")
        if not out_json.exists():
            raise ContainerError(f"no vitest report (exit {r.returncode}):\n{detail}")
        return r.returncode


def results(path: Path) -> dict[str, bool]:
    status, _, err = grade.load_results(str(path))
    if status is None:
        raise RuntimeError(err)
    return status


def build_baseline(runs: int = 3, force: bool = False) -> dict:
    """pass_to_pass candidates = ids that passed in all `runs` concurrent clean runs."""
    out = config.BASELINE_DIR
    summary_path = out / "baseline.json"
    if summary_path.exists() and not force:
        return json.loads(summary_path.read_text())
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(runs) as ex:
        list(ex.map(lambda i: _docker_vitest(out / f"run{i}" / "vitest.json", None, None), range(runs)))
    per_run = [results(out / f"run{i}" / "vitest.json") for i in range(runs)]
    all_ids = set().union(*per_run)
    stable = sorted(t for t in all_ids if all(r.get(t, False) for r in per_run))
    flaky = sorted(t for t in all_ids if t not in stable)
    summary = {"base_commit": config.BASE_COMMIT, "runs": runs, "total_ids": len(all_ids),
               "stable_passing": len(stable), "quarantined": flaky}
    (out / "pass_to_pass.json").write_text(json.dumps(stable, indent=0))
    summary_path.write_text(json.dumps(summary, indent=2))
    return summary


def stable_p2p() -> list[str]:
    return json.loads((config.BASELINE_DIR / "pass_to_pass.json").read_text())


def check(spec, work: Path) -> dict:
    """Run nop + oracle locally. Returns a verdict dict; fills spec.fail_to_pass on success."""
    feature_files = list(spec.feature_test_files)
    with ThreadPoolExecutor(2) as ex:
        f_nop = ex.submit(_docker_vitest, work / "nop" / "vitest.json", None, spec.feature_test_files)
        f_orc = ex.submit(_docker_vitest, work / "oracle" / "vitest.json",
                          spec.solution_patch, spec.feature_test_files)
        f_nop.result(); f_orc.result()
    nop, orc = results(work / "nop" / "vitest.json"), results(work / "oracle" / "vitest.json")
    feature_ids = sorted(t for t in orc if t.split("::", 1)[0] in feature_files)
    p2p = stable_p2p()
    v = {
        "feature_tests": len(feature_ids),
        "oracle_feature_failed": [t for t in feature_ids if not orc[t]],
        "nop_feature_passed": [t for t in feature_ids if nop.get(t, False)],
        "oracle_regressions": [t for t in p2p if not orc.get(t, False)][:30],
        "nop_regressions": [t for t in p2p if not nop.get(t, False)][:30],
    }
    v["ok"] = (len(feature_ids) >= 3 and not v["oracle_feature_failed"] and not v["nop_feature_passed"]
               and not v["oracle_regressions"] and not v["nop_regressions"])
    if v["ok"]:
        spec.fail_to_pass = feature_ids
        spec.pass_to_pass = p2p
    (work / "precheck.json").write_text(json.dumps(v, indent=2))
    return v
