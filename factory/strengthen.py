"""Mutation-guided test strengthening.

Surviving mutants are behaviour changes the hidden tests cannot see. We show them to the LLM, which must either
add precise tests (and, if needed, a matching rule in instruction.md) that kill them, or argue that a mutant is
equivalent. The reference patch is never changed. The strengthened package must pass the same gates again
(pre-check nop/oracle, Harbor nop 0.0 / oracle 1.0); mutation is re-run and before/after kill rates are logged.
If anything regresses, the original package is kept.

  python -m factory strengthen tasks/<id>
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from . import analyze, config, llm, mutate, package, precheck, validate
from .models import TaskSpec

SYSTEM = """You strengthen the hidden test-suite of a coding task. You are given the task's instruction.md, the
reference solution patch (correct, must NOT change), the current vitest feature test file, and SURVIVING MUTANTS:
small changes to the reference solution that the current tests fail to detect.

For each surviving mutant decide:
- KILL: add one or more focused tests that pass on the reference solution and fail on the mutant. If the behaviour
  is not yet stated in the instruction, add a precise rule (and an example) to the instruction so the hidden tests
  never check anything the agent was not told.
- EQUIVALENT: the mutant cannot change observable behaviour through the public API. Explain why in one line.

Keep every existing test (you may tighten them). Keep tests deterministic, offline, and importing only
`vitest` and `zod/v4`. Output strictly:
<instruction>
full updated instruction.md
</instruction>
<file path="SAME PATH AS THE CURRENT TEST FILE">
full updated test file
</file>
<equivalent>
one line per mutant id judged equivalent, e.g. "m2: reason" (empty if none)
</equivalent>
"""


def strengthen(task_dir: Path, max_attempts: int = 2) -> dict:
    before = json.loads((config.VALIDATION_DIR / "mutation" / f"{task_dir.name}.json").read_text())
    survivors = [r for r in before["results"] if not r["killed"]]
    log = {"task": task_dir.name, "before": {"killed": before["killed"], "mutants": before["mutants"]},
           "survivors": survivors, "attempts": []}
    out = config.VALIDATION_DIR / "strengthen"
    out.mkdir(parents=True, exist_ok=True)
    if not survivors:
        log["result"] = "nothing to strengthen"
        (out / f"{task_dir.name}.json").write_text(json.dumps(log, indent=2))
        return log

    files_root = task_dir / "tests" / "files"
    files = {str(p.relative_to(files_root)): p.read_text() for p in files_root.rglob("*.test.ts")}
    test_path, test_src = next(iter(files.items()))
    patch = (task_dir / "solution" / "solution.patch").read_text()
    instruction = (task_dir / "instruction.md").read_text()
    import tomllib
    meta = tomllib.loads((task_dir / "task.toml").read_text())
    md = meta["metadata"]
    mut_desc = "\n".join(f"- {r['id']} ({r['operator']}): `{r['line']}`  ->  `{r['mutated']}`" for r in survivors)
    prompt = (f"<instruction_current>\n{instruction}\n</instruction_current>\n<solution_patch>\n{patch}\n</solution_patch>\n"
              f'<test_file path="{test_path}">\n{test_src}\n</test_file>\n<surviving_mutants>\n{mut_desc}\n</surviving_mutants>')
    run_dir = config.RUNS_DIR / "strengthen" / f"{task_dir.name}-{time.strftime('%H%M%S')}"
    feedback = ""
    for attempt in range(1, max_attempts + 1):
        text = llm.ask(SYSTEM, prompt + feedback, context=analyze.source_context(), log_dir=run_dir / "llm",
                       tag=f"strengthen-{attempt}", effort="high")
        new_instr = llm.extract_tag(text, "instruction")
        new_files = {p: c for p, c in llm.extract_files(text).items() if p == test_path}
        equivalent = llm.extract_tag(text, "equivalent")
        if not new_instr or not new_files:
            feedback = f"\n\nPrevious output was missing <instruction> or the test file at path {test_path}."
            log["attempts"].append({"attempt": attempt, "error": "format"})
            continue
        spec = TaskSpec(id=task_dir.name, title=md.get("title", task_dir.name), category=md.get("category", ""),
                        summary=meta["task"].get("description", ""), instruction_md=new_instr, solution_patch=patch,
                        feature_test_files=new_files, difficulty=md.get("difficulty", "medium"))
        try:
            v = precheck.check(spec, run_dir / f"precheck-{attempt}")
        except Exception as e:
            feedback = f"\n\nYour previous version crashed the build/test run: {str(e)[:3000]}"
            log["attempts"].append({"attempt": attempt, "error": "precheck crashed"})
            continue
        log["attempts"].append({"attempt": attempt, "precheck_ok": v["ok"], "feature_tests": v["feature_tests"]})
        if not v["ok"]:
            feedback = f"\n\nYour previous version failed validation: {json.dumps({k: v[k] for k in v if k != 'ok'})[:3000]}"
            continue
        # stage in a temp folder, validate there, then swap in
        staged = config.RUNS_DIR / "strengthen-staged" / task_dir.name
        package.write_task(spec, staged)
        res = validate.validate(staged, config.VALIDATION_DIR / "harbor-strengthen" / task_dir.name)
        if not res["ok"]:
            log["attempts"][-1]["harbor"] = {"nop": res["nop"]["reward"], "oracle": res["oracle"]["reward"]}
            feedback = "\n\nHarbor matrix failed after strengthening; keep tests strictly within the instruction."
            continue
        after = mutate.mutate_task(staged, record_as=f"{task_dir.name}.strengthen-candidate")
        log["after"] = {"killed": after["killed"], "mutants": after["mutants"], "feature_tests": v["feature_tests"]}
        log["equivalent_claims"] = equivalent
        if after.get("killed_by_tests", 0) <= before.get("killed_by_tests", before["killed"]) and \
                after.get("kill_rate", 0) <= before.get("kill_rate", 0):
            log["result"] = "kept original (no improvement)"
            break
        backup = config.RUNS_DIR / "strengthen-backup" / task_dir.name
        if backup.exists():
            shutil.rmtree(backup)
        shutil.copytree(task_dir, backup)
        shutil.rmtree(task_dir)
        shutil.copytree(staged, task_dir)
        hb = config.VALIDATION_DIR / "harbor" / task_dir.name
        if hb.exists():
            shutil.rmtree(hb)
        shutil.copytree(config.VALIDATION_DIR / "harbor-strengthen" / task_dir.name, hb)
        mutate.mutate_task(task_dir)  # re-record mutation results under the final task name/path
        log["result"] = "strengthened"
        break
    else:
        log.setdefault("result", "kept original (strengthening failed validation)")
    (out / f"{task_dir.name}.json").write_text(json.dumps(log, indent=2))
    return log
