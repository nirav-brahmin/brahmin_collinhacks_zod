"""Unit tests for the pipeline itself (no Docker / LLM needed): python -m pytest tests -q"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from factory import mutate, pipeline  # noqa: E402
from factory.templates import grade  # noqa: E402


def _report(tmp, results):
    data = {"testResults": [{"name": f"/app/zod/{f}", "status": "passed" if all(s == "passed" for _, s in tests) else "failed",
                             "assertionResults": [{"fullName": n, "status": s} for n, s in tests]}
                            for f, tests in results.items()]}
    p = tmp / "vitest.json"
    p.write_text(json.dumps(data))
    return p


def _grade(tmp, results, f2p, p2p):
    t = tmp / "tests"
    t.mkdir(exist_ok=True)
    (t / "fail_to_pass.json").write_text(json.dumps(f2p))
    (t / "pass_to_pass.json").write_text(json.dumps(p2p))
    grade.OUT = str(tmp / "out")
    sys.argv = ["grade.py", str(_report(tmp, results)), str(t)]
    grade.main()
    return float((tmp / "out" / "reward.txt").read_text())


F = "packages/zod/src/v4/classic/tests/feat.test.ts"
R = "packages/zod/src/v4/classic/tests/old.test.ts"


def test_all_pass_is_one(tmp_path):
    assert _grade(tmp_path, {F: [("a", "passed"), ("b", "passed")], R: [("r", "passed")]},
                  [f"{F}::a", f"{F}::b"], [f"{R}::r"]) == 1.0


def test_partial_feature_is_fraction(tmp_path):
    assert _grade(tmp_path, {F: [("a", "passed"), ("b", "failed")], R: [("r", "passed")]},
                  [f"{F}::a", f"{F}::b"], [f"{R}::r"]) == 0.5


def test_any_regression_is_zero(tmp_path):
    assert _grade(tmp_path, {F: [("a", "passed")], R: [("r", "failed")]}, [f"{F}::a"], [f"{R}::r"]) == 0.0


def test_missing_tests_count_as_failed(tmp_path):
    assert _grade(tmp_path, {R: [("r", "passed")]}, [f"{F}::a"], [f"{R}::r"]) == 0.0


def test_missing_report_writes_zero_not_null(tmp_path):
    t = tmp_path / "tests"; t.mkdir()
    (t / "fail_to_pass.json").write_text(json.dumps([f"{F}::a"]))
    (t / "pass_to_pass.json").write_text("[]")
    grade.OUT = str(tmp_path / "out")
    sys.argv = ["grade.py", str(tmp_path / "nope.json"), str(t)]
    grade.main()
    assert (tmp_path / "out" / "reward.txt").read_text().strip() == "0.0"


def test_duplicate_occurrences_must_all_pass():
    # vitest reports runtime, compile-mode and typecheck results separately; typecheck prefixes the path
    assert grade.norm_name(F, "src/v4/classic/tests/feat.test.ts a") == "a"


def test_mutants_only_touch_added_lines():
    patch = "diff --git a/x.ts b/x.ts\n--- a/x.ts\n+++ b/x.ts\n@@ -1,1 +1,2 @@\n ctx === 1\n+  return a === b && c;\n"
    ms = mutate.generate_mutants(patch, limit=5)
    assert ms and all(" ctx === 1" in m["patch"] for m in ms)
    assert {m["operator"] for m in ms} >= {"negate-strict-eq", "and-to-or"}


def test_new_identifiers_excludes_hosts():
    analysis = {"factory_functions": ["prettifyError"], "checks": [], "schema_methods": {"_ZodString": ["trim"]}}
    idea = {"public_api": ["z.prettifyError(error, { includeCodes: true })"], "novel_tokens": ["includeCodes"]}
    assert pipeline.new_identifiers(idea, analysis) == ["includeCodes"]


def test_parse_package_extracts_edits_and_tests():
    text = ('<instruction>do X</instruction><edits><edit path="packages/zod/src/a.ts"><find>\nold\n</find>'
            '<replace>\nnew\n</replace></edit></edits><file path="packages/zod/src/v4/classic/tests/x.test.ts">t</file>')
    ins, edits, files = pipeline._parse_package(text)
    assert ins == "do X" and edits == [{"path": "packages/zod/src/a.ts", "find": "old", "replace": "new"}]
    assert list(files) == ["packages/zod/src/v4/classic/tests/x.test.ts"]
