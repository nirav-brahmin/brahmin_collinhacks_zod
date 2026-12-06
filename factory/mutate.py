"""Mutation testing: prove the feature tests catch deliberately broken reference solutions.

Deterministic operators are applied to the lines the solution patch ADDS (never context lines),
so every mutant still applies cleanly at base_commit. A mutant is "killed" when at least one
fail_to_pass test fails against it (i.e. Harbor reward would be < 1.0).
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import config, precheck

OPERATORS: list[tuple[str, str, str]] = [
    # name, regex, replacement
    # zod-aware: swap inclusive/exclusive bound checks, swap bounds, swap length/size checks
    ("inclusive-to-exclusive-gte", r"\bgte\(", "gt("),
    ("inclusive-to-exclusive-lte", r"\blte\(", "lt("),
    ("swap-min-max", r"\bmin\b(?!\s*[:?])", "max"),
    ("swap-push-shift", r"\.push\(", ".unshift("),
    ("swap-some-every", r"\.some\(", ".every("),
    ("swap-every-some", r"\.every\(", ".some("),
    ("drop-continue", r"^\s*continue;\s*$", "// continue removed"),
    ("swap-length-zero", r"\.length\s*===\s*0", ".length === 1"),
    ("issue-message-to-code", r"\.message\b(?!\s*[:=(])", ".code"),
    ("naive-path-format", r"toDotPath\(([^()]*)\)", r"\1.join('.')"),
    ("ignore-mapper", r"\bmapper\(([^()]*)\)", r"(\1 as any).message"),
    ("negate-strict-eq", r"===", "!=="),
    ("negate-strict-neq", r"!==", "==="),
    ("lt-to-lte", r"(?<=\s)<(?=\s)", "<="),
    ("gt-to-gte", r"(?<=\s)>(?=\s)", ">="),
    ("lte-to-lt", r"<=", "<"),
    ("gte-to-gt", r">=", ">"),
    ("and-to-or", r"&&", "||"),
    ("or-to-and", r"\|\|", "&&"),
    ("true-to-false", r"\btrue\b", "false"),
    ("false-to-true", r"\bfalse\b", "true"),
    ("off-by-one", r"(?<![\w.])(\d+)(?![\w.])", None),  # n -> n+1, handled below
    ("drop-trim", r"\.trim\(\)", ""),
    ("regex-plus-to-star", r"(\\[sdw])\+", r"\1*"),
    ("drop-negation", r"!(?=[\w(])", ""),
    ("empty-string-literal", r'"([^"\\]{1,40})"', '""'),
    ("return-early", r"^(\s*)(return\s+)(.+);\s*$", r"\1\2undefined as any;"),
]
SKIP_LINE = re.compile(r"^\s*(//|\*|/\*|import\b|export \{|export type|\}|\{|$)|^\s*_\w+ as \w+,\s*$")


def _added_lines(patch: str) -> list[int]:
    lines, out, in_hunk = patch.splitlines(), [], False
    for i, l in enumerate(lines):
        if l.startswith("@@"):
            in_hunk = True
        elif l.startswith("diff --git"):
            in_hunk = False
        elif in_hunk and l.startswith("+") and not l.startswith("+++"):
            if not SKIP_LINE.match(l[1:]):
                out.append(i)
    return out


def generate_mutants(patch: str, limit: int = 6) -> list[dict]:
    lines = patch.splitlines()
    mutants, seen, used_lines = [], set(), set()
    for op, rx, rep in OPERATORS:
        # prefer lines not mutated yet so mutants probe different logic, not one guard clause
        adds = _added_lines(patch)
        for i in sorted(adds, key=lambda k: k in used_lines):
            src = lines[i][1:]
            if "throw new Error(" in src and op in ("lte-to-lt", "gte-to-gt", "empty-string-literal"):
                continue  # these would only edit the error-message text
            if op == "swap-min-max" and re.search(r"\w+\([^)]*\)\s*\{\s*$", src):
                continue  # never mutate a signature: that is a compile error, not a logic fault
            if op == "off-by-one":
                new = re.sub(rx, lambda m: str(int(m.group(1)) + 1), src, count=1)
            else:
                new = re.sub(rx, rep, src, count=1, flags=re.M)
            if new == src or (i, new) in seen:
                continue
            seen.add((i, new))
            used_lines.add(i)
            mutated = lines[:i] + ["+" + new] + lines[i + 1:]
            mutants.append({"id": f"m{len(mutants) + 1}", "operator": op, "line": src.strip(),
                            "mutated": new.strip(), "patch": "\n".join(mutated) + "\n"})
            break  # one site per operator keeps mutants diverse
        if len(mutants) >= limit:
            break
    # always include a statement deletion of the first substantive added line
    adds = _added_lines(patch)
    if adds and len(mutants) < limit + 1:
        i = adds[len(adds) // 2]
        src = lines[i][1:]
        mutated = lines[:i] + ["+// mutant: statement removed"] + lines[i + 1:]
        mutants.append({"id": f"m{len(mutants) + 1}", "operator": "delete-statement", "line": src.strip(),
                        "mutated": "(removed)", "patch": "\n".join(mutated) + "\n"})
    return mutants


def _run_mutant(task_dir: Path, m: dict, files: dict[str, str], f2p: list[str], work: Path) -> dict:
    base = {k: m[k] for k in ("id", "operator", "line", "mutated")}
    out = work / m["id"] / "vitest.json"
    try:
        precheck._docker_vitest(out, m["patch"], files, only_files=sorted(files))
        st = precheck.results(out)
        failed = [t for t in f2p if not st.get(t, False)]
        reward = round((len(f2p) - len(failed)) / len(f2p), 4)
        return {**base, "reward": reward, "killed": reward < 1.0, "killed_by": "tests" if reward < 1.0 else None,
                "failing_tests": len(failed)}
    except precheck.BuildFailed as e:  # mutant does not compile: killed, but reported separately
        return {**base, "reward": 0.0, "killed": True, "killed_by": "build", "note": str(e)[:200]}
    except Exception as e:  # apply failure / docker trouble: invalid mutant, excluded from the rate
        return {**base, "reward": None, "killed": None, "killed_by": None, "invalid": True, "note": str(e)[:200]}


def mutate_task(task_dir: Path, limit: int = 8, parallel: int = 2, record_as: str | None = None) -> dict:
    patch = (task_dir / "solution" / "solution.patch").read_text()
    f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text())
    files_root = task_dir / "tests" / "files"
    files = {str(p.relative_to(files_root)): p.read_text() for p in files_root.rglob("*") if p.is_file()}
    name = record_as or task_dir.name
    work = config.RUNS_DIR / "mutation" / name
    mutants = generate_mutants(patch, limit)
    with ThreadPoolExecutor(parallel) as ex:
        res = list(ex.map(lambda m: _run_mutant(task_dir, m, files, f2p, work), mutants))
    valid = [r for r in res if not r.get("invalid")]
    killed = sum(bool(r["killed"]) for r in valid)
    res_all = res
    res = valid
    summary = {"task": name, "mutants": len(res), "killed": killed, "invalid_mutants": len(res_all) - len(res),
               "killed_by_tests": sum(r.get("killed_by") == "tests" for r in res),
               "kill_rate": round(killed / len(res), 3) if res else None, "results": res_all}
    outd = config.VALIDATION_DIR / "mutation"
    outd.mkdir(parents=True, exist_ok=True)
    (outd / f"{name}.json").write_text(json.dumps(summary, indent=2))
    return summary
