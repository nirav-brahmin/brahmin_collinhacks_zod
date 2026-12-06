"""Map zod's public API surface so ideation is grounded in what actually exists."""
from __future__ import annotations

import json
import re

from . import config

CLASSIC = "packages/zod/src/v4/classic"
CONTEXT_FILES = [
    f"{CLASSIC}/schemas.ts", f"{CLASSIC}/checks.ts", f"{CLASSIC}/external.ts", f"{CLASSIC}/errors.ts",
    f"{CLASSIC}/parse.ts", f"{CLASSIC}/coerce.ts",
    "packages/zod/src/v4/core/api.ts", "packages/zod/src/v4/core/checks.ts", "packages/zod/src/v4/core/schemas.ts",
    "packages/zod/src/v4/core/util.ts", "packages/zod/src/v4/core/errors.ts", "packages/zod/src/v4/core/regexes.ts",
]


def analyze(force: bool = False) -> dict:
    out = config.RUNS_DIR / "analysis.json"
    if out.exists() and not force:
        return json.loads(out.read_text())
    ws = config.WORKSPACE
    src = (ws / f"{CLASSIC}/schemas.ts").read_text()
    ifaces = {}
    for m in re.finditer(r"^export interface (_?Zod\w+)", src, re.M):
        body = src[m.end(): src.find("\n}\n", m.end())]
        methods = sorted(set(re.findall(r"^\s{2}(\w+)\??(?:<[^>]*>)?\(", body, re.M)))
        if methods:
            ifaces[m.group(1)] = sorted(set(ifaces.get(m.group(1), [])) | set(methods))
    exports = sorted(set(re.findall(r"^export function (\w+)", src, re.M)))
    checks = re.findall(r"_(\w+) as (\w+)", (ws / f"{CLASSIC}/checks.ts").read_text())
    tests = sorted(p.name for p in (ws / f"{CLASSIC}/tests").glob("*.test.ts"))
    a = {"base_commit": config.BASE_COMMIT, "schema_methods": ifaces, "factory_functions": exports,
         "checks": sorted({b for _, b in checks}), "classic_test_files": tests}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(a, indent=1))
    return a


def source_context() -> str:
    parts = ["# zod source at base commit " + config.BASE_COMMIT + "\n"]
    for rel in CONTEXT_FILES:
        parts.append(f'<source path="{rel}">\n{(config.WORKSPACE / rel).read_text()}\n</source>\n')
    ex = (config.WORKSPACE / f"{CLASSIC}/tests/string.test.ts").read_text()[:6000]
    parts.append(f'<example_test path="{CLASSIC}/tests/string.test.ts" note="first 6000 chars">\n{ex}\n</example_test>\n')
    return "".join(parts)
