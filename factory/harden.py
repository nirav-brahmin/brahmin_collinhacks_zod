"""Adversarial difficulty calibration: generator vs solver.

Loop: a real agent (default Claude Haiku 5.5) attempts the task with only instruction.md. If it scores 1.0, the
task is too easy for that model, so the generator receives the agent's own patch and must EXTEND the feature with
additional, realistic behaviour rules (edge cases, interactions, error details) that a quick implementation is
likely to miss, and update the reference patch + hidden tests. Every hardened version must pass the same gates
(pre-check, Harbor nop 0.0 / oracle 1.0); mutation results are recorded as evidence. Stops when the agent scores < 1.0 or after max_rounds.
Hardened versions are written as new tasks `<id>-h<round>`; the original task is untouched.

  python -m factory harden tasks/<id> --model claude-haiku-5-5 --rounds 2
"""
from __future__ import annotations

import json
import shutil
import time
import tomllib
from pathlib import Path

from . import analyze, config, llm, mutate, package, pipeline, precheck, repo, solve_eval, validate
from .models import TaskSpec

SYSTEM = """You are hardening a feature-development task for zod so that it better separates strong and weak
coding agents. An agent solved the current version perfectly; its patch is shown. Extend the SAME feature with
2-4 additional, realistic behaviour rules that a quick implementation would plausibly get wrong (precise edge
cases, interaction with optional/nullable/default/transform wrappers, exact issue shape/path/params, ordering,
type inference). Every new rule must be stated precisely in the instruction with an example; the hidden tests
must check only stated rules. Do not make the task ambiguous or artificially tricky; it must stay a realistic
feature a maintainer would accept. Keep all existing rules (you may refine wording).

Produce a COMPLETE new package in the usual format, against the ORIGINAL unmodified source:
<instruction>...</instruction>
<edits><edit path="..."><find>...</find><replace>...</replace></edit>...</edits>
<file path="packages/zod/src/v4/classic/tests/<slug>.test.ts">...</file>
"""


def _load(task_dir: Path) -> dict:
    files_root = task_dir / "tests" / "files"
    return {"instruction": (task_dir / "instruction.md").read_text(),
            "patch": (task_dir / "solution" / "solution.patch").read_text(),
            "tests": {str(p.relative_to(files_root)): p.read_text() for p in files_root.rglob("*.test.ts")},
            "meta": tomllib.loads((task_dir / "task.toml").read_text())}


def harden(task_dir: Path, model: str = "claude-haiku-5-5", rounds: int = 2, max_attempts: int = 3) -> dict:
    log = {"task": task_dir.name, "solver": model, "rounds": []}
    out = config.VALIDATION_DIR / "harden"
    out.mkdir(parents=True, exist_ok=True)
    current = task_dir
    repo.reset_to_base()  # never feed a dirty checkout to the LLM as "original source"
    res = solve_eval.attempt(current, model)
    if res.get("status") == "error":
        log["result"] = f"solver error: {res.get('note')}"
        (out / f"{task_dir.name}.json").write_text(json.dumps(log, indent=2))
        return log
    log["rounds"].append({"task": current.name, "solver_reward": res["reward"], "failed": res.get("failed_feature_tests")})
    run_dir = config.RUNS_DIR / "harden" / f"{task_dir.name}-{time.strftime('%H%M%S')}"
    for rnd in range(1, rounds + 1):
        if res["reward"] < 1.0:
            break
        cur = _load(current)
        agent_patch = (config.VALIDATION_DIR / "agent-eval" / current.name / model / "agent.patch").read_text()
        test_path, test_src = next(iter(cur["tests"].items()))
        base_prompt = (f"<instruction_current>\n{cur['instruction']}\n</instruction_current>\n"
                       f"<reference_patch>\n{cur['patch']}\n</reference_patch>\n"
                       f'<hidden_tests path="{test_path}">\n{test_src}\n</hidden_tests>\n'
                       f"<agent_patch_that_scored_1.0>\n{agent_patch}\n</agent_patch_that_scored_1.0>")
        prompt, previous, failure, spec = base_prompt, None, None, None
        for attempt in range(1, max_attempts + 1):
            if previous is not None:
                prompt = base_prompt + f"\n\nYour previous attempt failed validation:\n<failure>\n{failure}\n</failure>\n<previous>\n{previous}\n</previous>"
            text = llm.ask(SYSTEM, prompt, context=analyze.source_context(), log_dir=run_dir / "llm",
                           tag=f"harden-r{rnd}-a{attempt}", effort="high")
            previous = text
            instruction, edits, files = pipeline._parse_package(text)
            if not instruction or not edits or len(files) != 1:
                failure = "format invalid: need <instruction>, <edits>, exactly one test <file>"
                continue
            try:
                repo.reset_to_base()
                errs = repo.apply_edits(edits)
                patch = repo.diff() if not errs else ""
            except Exception as e:
                errs, patch = [f"applying edits crashed: {e}"], ""
            finally:
                repo.reset_to_base()
            if errs:
                failure = "\n".join(errs)
                continue
            m = cur["meta"]
            new_id = f"{task_dir.name}-h{rnd}"
            spec = TaskSpec(id=new_id, title=m["metadata"].get("title", new_id) + f" (hardened r{rnd})",
                            category=m["metadata"].get("category", ""), summary=m["task"].get("description", ""),
                            instruction_md=instruction, solution_patch=patch, feature_test_files=files,
                            difficulty="hard", attempts=attempt)
            try:
                v = precheck.check(spec, run_dir / f"r{rnd}-precheck-{attempt}")
            except Exception as e:
                failure, spec = f"build/test crashed: {str(e)[:4000]}", None
                continue
            if v["ok"]:
                break
            failure, spec = pipeline._failure_details(v, run_dir / f"r{rnd}-precheck-{attempt}"), None
        if spec is None:
            log["rounds"].append({"round": rnd, "result": "hardening failed validation"})
            break
        staged = package.write_task(spec, run_dir / "staged" / spec.id)
        hb_stage = run_dir / "harbor" / spec.id
        mx = validate.validate(staged, hb_stage)
        if not mx["ok"]:
            log["rounds"].append({"round": rnd, "result": "harbor failed",
                                  "nop": mx["nop"]["reward"], "oracle": mx["oracle"]["reward"]})
            break
        dest = config.TASKS_DIR / spec.id
        shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(staged), dest)
        hb = config.VALIDATION_DIR / "harbor" / spec.id
        shutil.rmtree(hb, ignore_errors=True)
        shutil.copytree(hb_stage, hb)
        mu = mutate.mutate_task(dest)
        current = dest
        res = solve_eval.attempt(current, model)
        if res.get("status") == "error":
            log["rounds"].append({"round": rnd, "task": spec.id, "result": f"solver error: {res.get('note')}"})
            break
        log["rounds"].append({"round": rnd, "task": spec.id, "feature_tests": len(spec.fail_to_pass),
                              "patch_lines": spec.solution_patch.count("\n"), "mutants": f"{mu['killed']}/{mu['mutants']}",
                              "solver_reward": res["reward"], "failed": res.get("failed_feature_tests")})
    log["final_task"] = current.name
    log["final_solver_reward"] = res["reward"]
    (out / f"{task_dir.name}.json").write_text(json.dumps(log, indent=2))
    return log
