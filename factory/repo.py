"""Local zod checkout management: clone, pin base commit, apply edits, produce patches."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from . import config


def git(*args: str, cwd: Path = config.WORKSPACE, check: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr}")
    return r.stdout


def ensure_clone() -> Path:
    ws = config.WORKSPACE
    if not (ws / ".git").exists():
        ws.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", config.REPO_URL + ".git", str(ws)], check=True)
    git("fetch", "-q", "--tags", "origin")
    reset_to_base()
    head = git("rev-parse", "HEAD").strip()
    if head != config.BASE_COMMIT:
        raise RuntimeError(f"checkout is {head}, expected {config.BASE_COMMIT}")
    return ws


def reset_to_base() -> None:
    git("checkout", "-q", "-f", config.BASE_COMMIT)
    git("reset", "-q", "--hard", config.BASE_COMMIT)
    git("clean", "-q", "-fdx", "-e", "node_modules")


def apply_edits(edits: list[dict]) -> list[str]:
    """Apply exact find/replace edits (or whole new files) on a clean base. Returns error list."""
    errors = []
    for e in edits:
        p = config.WORKSPACE / e["path"]
        if not str(p.resolve()).startswith(str((config.WORKSPACE / "packages").resolve())):
            errors.append(f"{e['path']}: edits must stay under packages/")
            continue
        if e.get("find") is None:  # new file
            if p.exists():
                errors.append(f"{e['path']}: file exists, use find/replace")
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(e["replace"])
            continue
        if not p.exists():
            errors.append(f"{e['path']}: file not found")
            continue
        s = p.read_text()
        n = s.count(e["find"])
        if n != 1:
            errors.append(f"{e['path']}: find text matched {n} times (must be exactly 1): {e['find'][:120]!r}")
            continue
        p.write_text(s.replace(e["find"], e["replace"], 1))
    return errors


def diff() -> str:
    git("add", "-A", "-N", ".")
    return git("diff", "--no-color", "--no-ext-diff")


def later_refs() -> list[str]:
    """Upstream refs newer than the base, used for the novelty check."""
    refs = ["origin/main"]
    tags = git("tag", "-l", "v4.*", "--sort=-v:refname").split()
    refs += [t for t in tags[:1]]  # newest release tag
    return refs


def grep_upstream(token: str) -> dict[str, int]:
    """Count identifier-like uses of `token` in non-test source + docs at base, newest tag and main."""
    pat = rf"(\.|\b){re.escape(token)}\s*(\(|:|\?:|=)|[\"']{re.escape(token)}[\"']"
    hits = {}
    for ref in [config.BASE_COMMIT] + later_refs():
        r = subprocess.run(["git", "grep", "-c", "-E", pat, ref, "--", "packages/zod/src", "packages/docs",
                            ":(exclude)**/tests/**", ":(exclude)**/*.test.ts"],
                           cwd=config.WORKSPACE, capture_output=True, text=True)
        if r.returncode not in (0, 1):  # 1 = no match; anything else is a real error, never "novel"
            raise RuntimeError(f"git grep failed on {ref}: {r.stderr.strip()[:300]}")
        hits[ref] = sum(int(l.rsplit(":", 1)[1]) for l in r.stdout.splitlines() if ":" in l)
    return hits
