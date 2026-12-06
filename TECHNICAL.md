# Technical explanation

## 1. Goal and approach

Track 1 asks for a **factory**, not hand-written tasks: a pipeline that reads a real repository at a real
commit and keeps producing realistic, verifiable feature-development tasks. Our design principle is
**"nothing ships unless a machine proved it"**. Every stage that can fail has an automated gate, and every
gate's evidence is written to disk.

```
zod @ v4.5.4 ─► baseline (3x full suite, flake quarantine)
            ─► analyze (public API surface)
            ─► ideate (LLM, 12 candidates, 6 categories)
            ─► novelty gate (identifier grep: base, newest tag, origin/main)
            ─► select (one per category, backups kept)
            ─► generate (LLM: instruction.md + exact find/replace edits + vitest file)
            ─► pre-check in Docker  ──fail──► failure report fed back to LLM (≤3 attempts)
            ─► package (Harbor 0.25 folder)
            ─► Harbor nop (=0.0) + oracle (=1.0)  ──fail──► rejected, logged
            ─► mutation testing (broken patches must lose reward)
            ─► report (REPORT.md / report.json)
```

## 2. Key design decisions

| Decision | Why |
|---|---|
| **Repo: zod, base tag v4.5.4** (`e8e206fa…`) | zod has a crisp public API, fast deterministic tests (~1 min for 7,847 assertions) and many natural extension points. v4.6.0+ replaced pnpm with the "nub" package manager; the official guide specifies `pnpm install && pnpm build` + vitest, so we pinned the newest release still on pnpm. |
| **One shared, self-contained Dockerfile** | Every task's `environment/Dockerfile` is byte-identical (node 24, pnpm 10.12.1, clone at base_commit, `pnpm install --frozen-lockfile && pnpm build`). Any task builds standalone; Docker's layer cache builds zod once per machine. |
| **Grader runs the full suite in one vitest pass** | `test.sh` copies the hidden feature tests in, rebuilds the package, runs vitest once with the JSON reporter, and `grade.py` applies the official formula: any `pass_to_pass` failure → 0.0, else passed/total `fail_to_pass`. `test.sh` always writes a reward (build and vitest are time-boxed at 300 s / 900 s, inside Harbor's 1200 s verifier limit). Before grading it **restores every existing test file, vitest/tsconfig config, package manifest and test-setup script to the base commit** and deletes untracked test files, so an agent cannot weaken the regression suite; stale report files are deleted first. |
| **Test ids aggregated across vitest projects** | zod's vitest config reports each test up to 3 times (runtime, compile-mode project, tsc typecheck). An id (`file::full name`) passes only if every occurrence passed, so type errors in an implementation also fail the task. |
| **Flake quarantine for regressions** | 4 clean baseline runs (1 solo + 3 concurrent under load). Only ids that passed in all 4 are regression tests (2,649). 17 ids were quarantined: timing-sensitive tests (ReDoS, "linear time", a randomized differential test) individually, and the bundle-size suites (`packages/treeshake`, `packages/resolution`) as whole files because they rebuild bundles and time out under load. All are and are listed in `validation/baseline/baseline.json`. This is what makes nop = 0.0 / oracle = 1.0 stable instead of flaky. |
| **LLM writes exact find/replace edits, not diffs** | LLM-written unified diffs often fail to apply. We apply exact, uniquely-matching find/replace edits to a clean checkout and let `git diff` produce `solution.patch`, which is therefore guaranteed to apply at base_commit. |
| **Pre-check before Harbor** | A fast Docker loop (`docker run --network none`) runs nop + oracle in parallel. Failures (vitest messages, type errors, unmatched edits) go back to the LLM. Harbor is only invoked on packages that already pass, which keeps the expensive matrix for confirmation. |
| **Verifier mode `shared`** | Harbor 0.25's `init` defaults to a *separate* verifier environment, where the oracle's code changes would not be visible to the tests. We use `environment_mode = "shared"`. |
| **`network_mode = "public"` in task.toml** | Harbor 0.25's Docker provider rejects `no-network` on hosts without nftables egress control (e.g. Docker Desktop on macOS), which would make tasks unrunnable for some judges. Offline-ness is instead **proven**: every pre-check and mutation run executes with `docker run --network none`, and no test touches the network. |
| **Package-only rebuild in test.sh** | zod's root `pnpm build` has a `postbuild` that reformats `src/`, making it newer than the build output and tripping zod's own stale-build test. `test.sh` runs `pnpm run -r --filter zod build` instead. |
| **Deterministic mutation testing** | Instead of asking an LLM for "broken" versions, we apply classic mutation operators (negate condition, `&&`↔`||`, off-by-one, drop `.trim()`, regex `+`→`*`, empty string literal, early return, delete statement) to lines the reference patch *adds*. A mutant is killed when the feature tests' reward drops below 1.0. Mutants that fail to build are reported separately (`killed_by: build`), so the kill rate is not inflated. |

## 2b. Beyond the validation matrix

| Component | What it does | Evidence |
|---|---|---|
| Mutation testing (`mutate.py`) | deterministic + zod-aware operators on the reference patch; invalid mutants (apply/infra errors) excluded; build-only kills reported separately | `validation/mutation/` (70/72 killed, 2 equivalent) |
| Test strengthening (`strengthen.py`) | surviving mutants go back to the LLM, which adds tests (+ matching instruction rules); re-validated before replacing | `validation/strengthen/` (unique: 5/7 → 8/9) |
| Isolated real-agent evaluation (`solve_eval.py`) | headless Claude Code (file tools only, no shell) gets ONLY `instruction.md` in a temp copy of zod outside this repo, with user/project settings disabled and the home directory denied; its diff is graded by the task's own tests + grader | `validation/agent-eval/` (Haiku 5.5 21/21, Sonnet 5.5 21/22) |
| Generator-vs-solver hardening (`harden.py`) | if the solver scores 1.0, the generator extends the feature with stated rules; every version re-passes Harbor | `tasks/*-h1`, `tasks/*-h2` (9 → 13 → 16 feature tests) |
| Anti-tamper verifier | `test.sh` restores tests/configs/manifests to base commit before grading | `validation/ANTI_TAMPER.md` (cheating attempt → 0.0) |
| Judge audit (`audit.py`) | checks repo against every guide rule and judging criterion | `validation/JUDGE_AUDIT.md` |
| Independent reviews | two separate reviewer agents (QA + backend) audited harness and pipeline; all blockers fixed | `docs/STATUS.md`, `validation/FAILURES.md` |

## 3. Variation strategy

Variation is enforced structurally, not by wording:

1. **Six behaviour categories**: `new_schema_method`, `new_validation_rule`, `transform_or_coercion_option`,
   `error_message_or_format`, `cross_feature_interaction`, `config_or_option_flag`. The selector takes at most
   **one task per category**, so the 5 tasks exercise different mechanisms (output transformation vs rejection
   rules vs error reporting vs options vs interactions).
2. Ideation is grounded in the extracted API surface and given the list of already-taken ideas, so it cannot
   re-propose the golden example or earlier tasks.
3. Each idea carries explicit `behaviour_rules`. Tests must check those rules, not names.

## 4. Novelty (features must not exist upstream)

For each candidate, its public identifiers and "novel tokens" are (a) checked against every method,
factory function and check name extracted from the base, and (b) `git grep`'d in `packages/zod/src` and
`packages/docs` at the base commit, the **newest release tag (v4.6.7)** and **origin/main**. Any hit rejects
the idea; rejections are logged in `runs/<run>/selection.json`.

## 5. Assumptions

- "Existing tests pass" is defined per test id over repeated runs; quarantined flaky tests are excluded from
  `pass_to_pass` (documented, not hidden).
- Tasks target zod's classic API (`zod/v4`); `zod/mini` parity is not required unless the instruction says so.
- Feature tests are hidden from the agent (only `instruction.md` is visible), so every behaviour the tests
  check must be stated in the instruction. The generation prompt enforces this.

## 6. Models and AI tools used (declared per the rules)

| Tool / model | Where | Purpose |
|---|---|---|
| **Claude Opus 5.5** (`claude-opus-5-5`) | inside the pipeline | ideation and task generation (instruction, reference patch, tests), self-repair on failures |
| **Claude Code** (CLI 2.1.x, headless `claude -p`, tools disabled) | inside the pipeline | default LLM transport when no `ANTHROPIC_API_KEY` is set (uses a Claude Code subscription) |
| **Claude Haiku 5.5** (`claude-haiku-5-5`), **Claude Sonnet 5.5** (`claude-sonnet-5-5`) via headless Claude Code with file tools | evaluation only | isolated real-agent solvers for difficulty calibration and hardening; never used to generate tasks |
| **Anthropic Python SDK** (`anthropic` 2.x) | inside the pipeline | alternate transport when `ANTHROPIC_API_KEY` is set (streaming, prompt caching of the repo source) |
| **Claude Code** (interactive, Opus 5.5, incl. reviewer sub-agents) | development | used by the team as a coding assistant to write, review and debug this repository |
| Harbor 0.25.0, Docker, vitest 4, tsc | validation | official matrix, test execution, type checking |

No other models or agents were used.

## 7. Reused components

- **Harbor 0.25** task format, `harbor init` template (schema_version 1.4) and `nop` / `oracle` agents.
- zod's own toolchain: pnpm, its vitest workspace config (incl. compile-mode project and tsc typecheck).
- SWE-bench conventions for `fail_to_pass.json` / `pass_to_pass.json`.

## 8. Limitations and next steps

- All shipped tasks were generated through the Claude Code CLI transport. The Anthropic-SDK transport
  (`ANTHROPIC_API_KEY`) is implemented with the documented streaming + prompt-caching API but was not exercised
  in our runs (no API key during the hackathon).
- The real-agent evaluation (`solve`) grades in Docker without the anti-tamper reset that `test.sh` performs;
  agent diffs to test files are excluded instead.

- Novelty is an identifier-level check; a semantically equivalent feature under a different name could slip
  through. A next step is an LLM judge comparing against zod's changelog.
- Mutation operators are syntactic; LLM-proposed "plausible wrong" implementations would be a stronger probe.
- One repository (zod). The pipeline's repo-specific parts are isolated in `config.py`, `templates/` and
  `analyze.py`.
