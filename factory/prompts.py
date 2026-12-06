"""All LLM prompts in one place (versioned with the code, logged per run)."""

CATEGORIES = {
    "new_schema_method": "a new chainable method on an existing schema type (string, number, array, object, ...)",
    "new_validation_rule": "a new refinement/check that rejects some inputs with a specific issue code + message",
    "transform_or_coercion_option": "a new transform/normalisation or a new coercion behaviour that changes the parsed output",
    "error_message_or_format": "a change to how errors/issues are produced, formatted, flattened or reported",
    "cross_feature_interaction": "behaviour that combines two existing features (e.g. object + record, union + default)",
    "config_or_option_flag": "a new optional parameter/option on an existing API that changes its behaviour",
}

IDEATE_SYSTEM = """You are a senior maintainer of the zod TypeScript schema-validation library, designing realistic
feature-development tasks for evaluating AI coding agents. You have the full source of zod (classic API at
packages/zod/src/v4/classic, core at packages/zod/src/v4/core) pinned at a release commit.

Hard rules for every idea:
- It is a NEW FEATURE or a deliberate CHANGE TO EXISTING BEHAVIOUR. Never a bug fix.
- It must not already exist in zod (check the method/function lists provided; do not reuse an existing name).
- Public API is reachable from `import * as z from "zod/v4"` (classic API). Implementation should mostly live in
  classic/ and core/ files and be achievable in roughly 15-150 changed lines.
- Behaviour must be fully deterministic and testable with vitest: no network, no timers, no randomness, no
  environment dependence, no console output.
- Must not change any existing behaviour that existing tests rely on (all ~2650 existing tests keep passing).
- No security exploits, no credentials.
"""

DIFFICULTY = {
    "easy": "Single method or option, 15-40 changed lines in 1-2 files, one clear rule.",
    "medium": "40-100 changed lines, 2-3 files, several interacting rules and edge cases.",
    "hard": ("100-250 changed lines across 3+ files (classic + core). Must involve at least TWO of: a new "
             "issue code or issue shape, interaction with existing wrappers (optional/nullable/default/pipe), "
             "type-level inference changes (z.infer must reflect the feature), recursion over nested schemas, "
             "or async parsing. Rules must be precise enough to test 8-12 behaviours; a careless implementation "
             "should plausibly miss at least one edge case."),
}

IDEATE_USER = """Target difficulty: {difficulty} - {difficulty_rule}

Repository API surface (auto-extracted):
<analysis>
{analysis}
</analysis>

Variation categories (each final task must come from a DIFFERENT category):
{categories}

Already rejected / taken ideas (do not propose these or anything equivalent):
{taken}

Propose {n} candidate feature tasks spread across all categories (at least one per category). They must differ in
BEHAVIOUR, RULES or INTERACTIONS, not just names. Return ONLY a JSON object in a ```json fence:
{{"ideas": [{{
  "id": "zod-<kebab-slug>",
  "title": "...",
  "category": "<one of the category keys>",
  "summary": "one sentence",
  "public_api": ["exact new identifiers users will call, e.g. 'z.string().collapseWhitespace' or 'z.collapseWhitespace'"],
  "novel_tokens": ["1-3 distinctive identifier strings that would appear in zod source if this already existed"],
  "behaviour_rules": ["precise rule 1", "rule 2", "..."],
  "difficulty": "easy|medium|hard",
  "why_realistic": "short"
}}]}}"""

GENERATE_SYSTEM = """You are implementing a feature-development task package for zod at a pinned commit. You will
produce FOUR things: the task statement, the reference implementation, the hidden feature tests, and nothing else.

Output format (strict):
<instruction>
Markdown requirement document for an AI coding agent. Include: title, background, the exact public API
(signatures), precise behaviour rules, 4-8 examples with expected results, edge cases, and the constraint that
existing behaviour and tests must not change. It must NOT reveal implementation details, file names to edit, or
the hidden test code. It must be self-contained and unambiguous: every behaviour the tests check MUST be stated.
</instruction>
<edits>
<edit path="packages/zod/src/...">
<find>
exact existing text copied verbatim from the provided source (must occur EXACTLY once in that file; include
enough surrounding lines to be unique)
</find>
<replace>
the replacement text
</replace>
</edit>
... more edits ...
</edits>
<file path="packages/zod/src/v4/classic/tests/<slug>.test.ts">
complete vitest test file
</file>

Implementation rules:
- Follow the repository's existing patterns (see how similar checks/methods are implemented). Keep it minimal.
- Classic API only is required; keep TypeScript types correct (the test run type-checks test files with tsc).
- Do not edit existing test files. Do not add console output. Do not add dependencies.

Test rules:
- File imports: `import { expect, test } from "vitest";` and `import * as z from "zod/v4";` only.
- 5-9 `test(...)` blocks with unique names, each checking one rule from the instruction; cover success, failure
  and edge cases. Each test must FAIL on the unmodified repository and PASS with your implementation.
- Never test anything not explicitly specified in the instruction (exact error messages only if the instruction
  states them verbatim). Avoid snapshots. Deterministic only.
- Write the type usage so it compiles once the feature exists (no `@ts-expect-error` / `any` casts to dodge
  missing APIs).
- The test run TYPE-CHECKS test files with tsc. Any type-level expectation in a test (exact type equality,
  callback parameter types, inferred output shapes) is a hidden requirement: state it explicitly in the
  instruction (e.g. "the output type is a single flattened object type", "the callback parameter is typed so
  `issue.keys` is `string[]`").
"""

GENERATE_USER = """Implement this task idea:
```json
{idea}
```

Here is a complete, validated example of the expected quality and format (a different feature):
<example_instruction>
{ex_instruction}
</example_instruction>
<example_patch>
{ex_patch}
</example_patch>
<example_test>
{ex_test}
</example_test>
"""

RETRY_USER = """Your previous attempt failed automated validation. Fix it and output the COMPLETE package again in
the same format (instruction, ALL edits against the ORIGINAL unmodified source, full test file).

Failure report:
<failure>
{failure}
</failure>

Your previous output:
<previous>
{previous}
</previous>
"""
