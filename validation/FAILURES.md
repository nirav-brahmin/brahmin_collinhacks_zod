# Failure log and manual interventions

Honest record of everything that failed during development, and every manual step. Pipeline-level retries
per generated task are logged automatically in `runs/<run>/tasks/<id>/attempts.json`.

## Infrastructure findings (fixed in code, not by hand-editing outputs)

| # | Symptom | Root cause | Fix |
|---|---|---|---|
| 1 | Planned base v4.6.7 had no pnpm | zod v4.6.0+ switched `packageManager` to "nub" | Pinned v4.5.4 (newest pnpm release); documented in `docs/base-commit.md` |
| 2 | Golden oracle run: `default-locale.test.ts` failed ("built output is older than src") | Copying feature tests into `src/` after build makes zod's stale-build guard fire | `test.sh` rebuilds the package after copying tests |
| 3 | Rebuild still risky | root `pnpm build` runs `postbuild` = `biome format --write .`, which rewrites `src/` after building | `test.sh` uses `pnpm run -r --filter zod build` (package only) |
| 4 | `to-json-schema.test.ts › … converts in linear time` failed when 2 containers ran at once | wall-clock performance assertions | Flake quarantine: 4 baseline runs, 11 unstable ids excluded from `pass_to_pass` (`validation/baseline/baseline.json`) |
| 5 | Harbor returned no reward (`reward=None`) for golden | Harbor 0.25 Docker provider raises `network_mode='no-network' is not supported` on Docker Desktop (no nftables egress control) | `network_mode = "public"`; offline execution proven via `docker run --network none` in pre-check + mutation |
| 6 | (pre-empted) oracle changes invisible to verifier | `harbor init` defaults to `verifier.environment_mode = "separate"` | `environment_mode = "shared"` |
| 8 | Task 2 attempt 1: treeshake test failed in BOTH nop and oracle runs under concurrent load | bundle-size suites time out under load | `packages/treeshake/*` and `packages/resolution/*` excluded from regression lists as whole files (2649 stable tests) |
| 7 | Mutation operator `gt-to-gte` mutated a TypeScript generic `<string>` | operator regex too loose | operators now require whitespace around `<`/`>`; build-only kills reported separately |

## Manual steps

- `tasks/_golden` (`collapseWhitespace`) was **hand-built on purpose** as the golden reference that proves the
  harness (Dockerfile, test.sh, grader) before automation. It is used as the few-shot example for generation
  and is **not counted** among the 5 generated tasks.
- No generated task output has been hand-edited. If that changes, it will be listed here with the diff.

## Generation-time failures

Run `runs/20261205-224220` (5/5 accepted). Every failure below was handled by the pipeline itself (no hand edits):

| Task | Attempt | Stage | What failed | Resolution |
|---|---|---|---|---|
| `zod-array-unique` | 1 | precheck | regressions in both nop and oracle (environment flake) | regenerated automatically |
| `zod-group-errors-by-path` | 1 | precheck | Build or test run crashed (TypeScript/build error?): | regenerated automatically |

Run `runs/20261205-223828` was stopped by us after ideation: the novelty gate rejected 8/12 ideas on false positives (words in comments, host API names). The gate was fixed (identifier patterns, non-test source only, host vs new identifiers) and the same ideas were reused via `--ideas`.

## Post-generation improvement

- `zod-array-unique`: mutation testing left 2 surviving mutants; `python -m factory strengthen` had the LLM add 3 tests (+ matching instruction rules). Re-validated: precheck ok, Harbor nop 0.0 / oracle 1.0, mutants 8/9 killed. The remaining survivor (`onattach.push` -> `unshift`) only reorders internal attach callbacks and is equivalent.


## Manual clarifications (instruction text only; tests and reference patches unchanged)

After an independent fairness review (every hidden assertion mapped to an instruction rule), two type-level
requirements enforced by vitest's tsc typecheck were not stated explicitly. We added one sentence to each
affected `instruction.md` and fixed the cause in the generator prompt (`factory/prompts.py`: type-level
expectations must be stated), so future tasks state them automatically:

- `zod-object-rename-keys`, `-h1`, `-h2`: "The output type must be a single flattened object type (no intersection types) ..."
- `zod-object-exclusive-keys`: "Its parameter is statically typed so that `issue.keys` and `issue.present` are `string[]` ..."

Grading is unaffected (instruction.md is not used by the verifier); Harbor nop/oracle results stand.

## Grader fix: lint must not decide rewards (found Sun 6 Dec 10:15)

zod's `packages/zod` `postbuild` runs `biome check --write .`. Lint findings that are not auto-fixable
(e.g. `noUnnecessaryContinue`) made `pnpm build` exit non-zero, so `test.sh` scored **correct but
differently-styled code as 0.0**. Found while analysing real-agent failures. Fix: the verifier and pre-check
now build compile-only (`zshy --project tsconfig.build.json` + the stub package.json script); type errors still
fail because vitest type-checks the tests with tsc. All saved agent patches were re-graded (no new agent runs):
5 of 6 recorded failures were lint-only and are now 1.0; 1 is a genuine TypeScript error. Every task was
re-validated with Harbor afterwards (`python -m factory finalize`).

## Equivalent mutants (not counted as test gaps)

- `zod-array-unique`: `inst._zod.onattach.push(...)` → `unshift(...)` only reorders internal attach callbacks; no observable behaviour change.
- `zod-object-exclusive-keys`: `if (!input || typeof input !== "object") return;` → `&&` in a guard that only runs after the object schema has already validated `input` as a plain object, so the changed branch is unreachable through the public API.
