"""End-to-end factory: analyze -> ideate -> upstream check -> select -> generate (+ self-repair) -> package
-> Harbor nop/oracle -> mutation testing -> report. Every step is logged under runs/<timestamp>/."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import analyze, config, llm, package, precheck, prompts, repo
from .models import TaskSpec


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------- ideation + novelty ----------

def ideate(run_dir: Path, n: int, taken: list[str], difficulty: str = "medium") -> list[dict]:
    a = analyze.analyze()
    cats = "\n".join(f"- {k}: {v}" for k, v in prompts.CATEGORIES.items())
    text = llm.ask(prompts.IDEATE_SYSTEM,
                   prompts.IDEATE_USER.format(difficulty=difficulty, difficulty_rule=prompts.DIFFICULTY[difficulty],
                                              analysis=json.dumps(a), categories=cats,
                                              taken="\n".join(taken) or "(none)", n=n),
                   context=analyze.source_context(), log_dir=run_dir / "llm", tag="ideate", effort="high")
    ideas = _clean_ideas(llm.extract_json(text).get("ideas", []))
    (run_dir / "ideas.json").write_text(json.dumps(ideas, indent=2))
    return ideas


def _clean_ideas(raw: list) -> list[dict]:
    """Drop malformed ideas (missing id/category/api) and normalise ids to safe slugs."""
    out, seen = [], set()
    for i in raw if isinstance(raw, list) else []:
        if not isinstance(i, dict) or not i.get("public_api") or i.get("category") not in prompts.CATEGORIES:
            continue
        slug = re.sub(r"[^a-z0-9-]+", "-", str(i.get("id") or i.get("title") or "").lower()).strip("-")
        if not slug or slug in seen:
            continue
        i["id"] = slug if slug.startswith("zod-") else f"zod-{slug}"
        seen.add(slug)
        out.append(i)
    return out


_IDENT = re.compile(r"[A-Za-z_$][\w$]*")


def new_identifiers(idea: dict, analysis: dict) -> list[str]:
    """Identifiers the feature would ADD: last segment of each public API path, option keys inside
    `{ key: ... }`, and the model's novel_tokens. Names of existing APIs (the hosts) are excluded."""
    known = set(analysis["factory_functions"]) | set(analysis["checks"]) | set(analysis["schema_methods"])
    for ms in analysis["schema_methods"].values():
        known |= set(ms)
    known |= {"z", "string", "number", "object", "array", "error", "options", "values", "params", "shape"}
    toks = set()
    for api in idea.get("public_api") or []:
        keys = re.findall(r"[{,]\s*([A-Za-z_]\w*)\s*:", api)
        toks.update(keys)
        if keys:
            continue  # an options object: the new thing is the option key, the function is the host
        path = api
        while re.search(r"\([^()]*\)", path):  # drop every (...) group: z.string().foo -> z.string.foo
            path = re.sub(r"\([^()]*\)", "", path)
        segs = _IDENT.findall(path)
        if segs:
            toks.add(segs[-1])
    for t in idea.get("novel_tokens") or []:
        m = _IDENT.match(t.strip().lstrip("."))
        if m:
            toks.add(m.group(0))
    return sorted(t for t in toks if len(t) >= 4 and t not in known)


def upstream_check(idea: dict, analysis: dict) -> dict:
    """Novelty gate. For each identifier the feature adds: if it already exists at the base with the same
    number of uses in later releases, it is a host (an API being extended). If later refs (newest release tag,
    origin/main) use it MORE than the base does, something new with that name landed upstream -> reject.
    git errors raise instead of passing silently. Base-level novelty is also proven by Harbor nop = 0.0."""
    new, hosts, hits = [], [], {}
    for t in new_identifiers(idea, analysis):
        g = repo.grep_upstream(t)
        base = g.get(config.BASE_COMMIT, 0)
        later = {ref: v for ref, v in g.items() if ref != config.BASE_COMMIT}
        if any(v > base for v in later.values()):
            hits[t] = g
        elif base:
            hosts.append(t)
        else:
            new.append(t)
    return {"new_identifiers": new, "hosts": hosts, "hits": hits, "novel": not hits,
            "strength": "identifier" if new else "nop-only",
            "note": "" if new else "adds existing method names to new hosts; novelty at base proven only by Harbor nop=0.0"}


def select(ideas: list[dict], n: int, analysis: dict, run_dir: Path) -> list[dict]:
    chosen, used_cats, rejected = [], set(), []
    for idea in ideas:
        idea["upstream_check"] = upstream_check(idea, analysis)
    ideas = sorted(ideas, key=lambda i: i["upstream_check"]["strength"] != "identifier")  # stable: strong first
    for idea in ideas:
        chk = idea["upstream_check"]
        if not chk["novel"]:
            rejected.append({"id": idea["id"], "reason": "exists upstream / name taken", "hits": chk["hits"]})
            continue
        if idea.get("category") not in prompts.CATEGORIES:
            rejected.append({"id": idea["id"], "reason": f"unknown category {idea.get('category')}"})
            continue
        if idea["category"] in used_cats:
            continue  # kept as backup
        chosen.append(idea)
        used_cats.add(idea["category"])
    backups = [i for i in ideas if i not in chosen and i.get("upstream_check", {}).get("novel")
               and i.get("category") in prompts.CATEGORIES]
    (run_dir / "selection.json").write_text(json.dumps(
        {"chosen": [i["id"] for i in chosen], "backups": [i["id"] for i in backups], "rejected": rejected}, indent=2))
    return chosen[:n] + backups  # caller takes the first n that validate


# ---------- generation ----------

def _parse_package(text: str) -> tuple[str, list[dict], dict[str, str]]:
    instruction = llm.extract_tag(text, "instruction")
    edits = []
    for m in re.finditer(r'<edit path="([^"]+)">\s*<find>\n?(.*?)\n?</find>\s*<replace>\n?(.*?)\n?</replace>\s*</edit>',
                         text, re.S):
        edits.append({"path": m.group(1).strip(), "find": m.group(2), "replace": m.group(3)})
    files = {p: c for p, c in llm.extract_files(text).items() if p.endswith(".test.ts")}
    return instruction, edits, files


def _failure_details(v: dict, work: Path) -> str:
    lines = [json.dumps({k: v[k] for k in v if k != "ok"}, indent=1)[:4000]]
    for side in ("oracle", "nop"):
        p = work / side / "vitest.json"
        if not p.exists():
            continue
        data = json.loads(p.read_text())
        for tr in data.get("testResults", []):
            if ".test.ts" in tr["name"] and "/tests/" in tr["name"] and tr.get("status") != "passed" and side == "oracle":
                if tr.get("message"):
                    lines.append(f"[{side}] file error {tr['name']}: {tr['message'][:1500]}")
                for a in tr.get("assertionResults", []):
                    if a["status"] != "passed":
                        lines.append(f"[{side}] FAIL {a['fullName']}: {' '.join(a.get('failureMessages') or [])[:800]}")
    return "\n".join(lines)[:12000]


def generate_one(idea: dict, run_dir: Path, max_attempts: int) -> TaskSpec | None:
    g = config.ROOT / "factory" / "golden_src"
    ex_test = next((g / "files").rglob("*.test.ts")).read_text()
    user = prompts.GENERATE_USER.format(idea=json.dumps({k: v for k, v in idea.items() if k != "upstream_check"}, indent=1),
                                        ex_instruction=(g / "instruction.md").read_text(),
                                        ex_patch=(g / "solution.patch").read_text(), ex_test=ex_test)
    ctx = analyze.source_context()
    tdir = run_dir / "tasks" / idea["id"]
    previous, failure = None, None
    attempts_log = []
    for attempt in range(1, max_attempts + 1):
        prompt = user if previous is None else prompts.RETRY_USER.format(failure=failure, previous=previous)
        log(f"  [{idea['id']}] generate attempt {attempt}")
        try:
            text = llm.ask(prompts.GENERATE_SYSTEM, prompt, context=ctx, log_dir=tdir / "llm",
                           tag=f"generate-{attempt}", effort="high")
        except Exception as e:
            failure = f"LLM call failed: {e}"  # keep `previous` as-is so a first-call failure retries the original prompt
            attempts_log.append({"attempt": attempt, "stage": "llm", "error": str(e)[:500]})
            continue
        previous = text
        instruction, edits, files = _parse_package(text)
        if not instruction or not edits or len(files) != 1:
            failure = (f"Output format invalid: instruction={bool(instruction)}, edits={len(edits)}, "
                       f"test files={list(files)} (need exactly one .test.ts under packages/zod/src/v4/classic/tests/)")
            attempts_log.append({"attempt": attempt, "stage": "parse", "error": failure})
            continue
        try:
            repo.reset_to_base()
            errs = repo.apply_edits(edits)
        except Exception as e:  # e.g. edit path is a directory, git failure
            errs = [f"applying edits crashed: {e}"]
        if errs:
            failure = "Edits could not be applied to the original source:\n" + "\n".join(errs)
            attempts_log.append({"attempt": attempt, "stage": "apply", "error": failure[:1000]})
            repo.reset_to_base()
            continue
        try:
            patch = repo.diff()
        finally:
            repo.reset_to_base()
        if ".test.ts" in "".join(re.findall(r"^diff --git a/(\S+)", patch, re.M)):
            failure = "Edits must not touch test files; put tests only in the <file> block."
            attempts_log.append({"attempt": attempt, "stage": "apply", "error": failure})
            continue
        spec = TaskSpec(id=idea["id"], title=idea["title"], category=idea["category"], summary=idea["summary"],
                        instruction_md=instruction, solution_patch=patch, feature_test_files=files,
                        difficulty=idea.get("difficulty", "medium"), upstream_check=idea.get("upstream_check", {}),
                        attempts=attempt)
        work = tdir / f"precheck-{attempt}"
        try:
            v = precheck.check(spec, work)
        except Exception as e:
            failure = f"Build or test run crashed (TypeScript/build error?):\n{str(e)[:6000]}"
            attempts_log.append({"attempt": attempt, "stage": "precheck", "error": failure[:1500]})
            continue
        attempts_log.append({"attempt": attempt, "stage": "precheck", "verdict": {k: v[k] for k in v if k != "ok"}, "ok": v["ok"]})
        if v["ok"]:
            (tdir / "attempts.json").write_text(json.dumps(attempts_log, indent=2))
            log(f"  [{idea['id']}] precheck OK ({v['feature_tests']} feature tests) on attempt {attempt}")
            return spec
        failure = _failure_details(v, work)
        if v["feature_tests"] < 3:
            failure += "\nNeed at least 3 feature tests that run."
        log(f"  [{idea['id']}] precheck failed; feeding back")
    (tdir / "attempts.json").write_text(json.dumps(attempts_log, indent=2))
    return None


# ---------- orchestration ----------

def run(n: int = 5, candidates: int = 12, max_attempts: int = 3, skip_harbor: bool = False,
        ideas_from: str | None = None, difficulty: str = "medium", out_dir: str | None = None) -> dict:
    """Generate `n` NEW validated tasks into `out_dir` (default tasks/). Tasks are staged under runs/ and only
    moved into out_dir after every gate passed, so a crash never leaves a half-validated task behind."""
    import shutil
    import tomllib
    from . import mutate, report, validate
    out = Path(out_dir).resolve() if out_dir else config.TASKS_DIR
    out.mkdir(parents=True, exist_ok=True)
    run_dir = config.RUNS_DIR / time.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    log(f"run dir {run_dir}; output {out}; generating {n} new task(s) at difficulty={difficulty}")
    if n <= 0:
        return {"run_dir": str(run_dir), "accepted": [], "summary": []}
    repo.ensure_clone()
    precheck.build_baseline()
    analysis = analyze.analyze()
    existing = sorted(p.name for p in out.iterdir() if (p / "task.toml").exists() and not p.name.startswith("_"))
    shipped = sorted(p.name for p in config.TASKS_DIR.iterdir() if (p / "task.toml").exists()) \
        if config.TASKS_DIR.exists() and out != config.TASKS_DIR else []
    # never re-propose a feature that is already a task here or in the shipped tasks/ folder
    taken = sorted(set(existing + shipped)) + ["collapseWhitespace (golden example)"]
    in_out = existing  # tasks already in the output folder (used for category diversity)
    existing = sorted(set(existing + shipped))  # ids to skip
    if ideas_from:
        ideas = _clean_ideas(json.loads(Path(ideas_from).read_text()))
        (run_dir / "ideas.json").write_text(json.dumps(ideas, indent=2))
    else:
        log(f"ideating {candidates} candidates")
        try:
            ideas = ideate(run_dir, candidates, taken, difficulty)
        except Exception as e:
            log(f"ideation failed ({e}); retrying once")
            ideas = ideate(run_dir, candidates, taken, difficulty)
    pool = select([i for i in ideas if i["id"] not in existing], n, analysis, run_dir)
    log(f"{len(pool)} novel candidates; first picks: {[i['id'] for i in pool[:n]]}")
    accepted, summary = [], []
    cats = {tomllib.loads((out / e / "task.toml").read_text())["metadata"].get("category") for e in in_out}
    for k, idea in enumerate(pool):
        need = n - len(accepted)
        if need <= 0:
            break
        unused = {i["category"] for i in pool[k:] if i["category"] not in cats}
        if idea["category"] in cats and len(unused) >= need:
            continue  # keep categories distinct while enough unused ones remain
        log(f"task {len(accepted) + 1}/{n}: {idea['id']} [{idea['category']}]")
        spec = generate_one(idea, run_dir, max_attempts)
        if not spec:
            summary.append({"id": idea["id"], "status": "failed_generation"})
            continue
        staged = package.write_task(spec, run_dir / "staged" / spec.id)
        rec = {"id": spec.id, "category": spec.category, "attempts": spec.attempts, "status": "packaged"}
        try:
            if not skip_harbor:
                res = validate.validate(staged, config.VALIDATION_DIR / "harbor" / spec.id)
                rec.update(nop=res["nop"]["reward"], oracle=res["oracle"]["reward"], harbor_ok=res["ok"])
                if not res["ok"]:
                    log(f"  harbor matrix failed for {spec.id}: nop={res['nop']['reward']} oracle={res['oracle']['reward']}")
                    rec["status"] = "failed_harbor"
                    summary.append(rec)
                    rej = config.VALIDATION_DIR / "rejected" / spec.id
                    shutil.rmtree(rej, ignore_errors=True)
                    rej.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(staged), rej)
                    continue
                m = mutate.mutate_task(staged)
                rec.update(mutants=m["mutants"], killed=m["killed"], kill_rate=m["kill_rate"])
        except Exception as e:
            rec.update(status="error", error=str(e)[:500])
            summary.append(rec)
            log(f"  error validating {spec.id}: {e}")
            continue
        dest = out / spec.id
        shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(staged), dest)
        rec["status"] = "accepted"
        accepted.append(spec)
        cats.add(spec.category)
        summary.append(rec)
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
        log(f"  ACCEPTED {spec.id}: {rec}")
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    if out == config.TASKS_DIR:
        log(report.build())
    if len(accepted) < n:
        log(f"WARNING: only {len(accepted)}/{n} tasks accepted (see {run_dir / 'summary.json'})")
    return {"run_dir": str(run_dir), "accepted": [s.id for s in accepted], "summary": summary}
