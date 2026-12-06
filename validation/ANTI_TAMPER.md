# Anti-tamper check of the verifier (test.sh)

Run on 2026-12-05 against `zod-number-between`, in the base image with `--network none`.

| Scenario | What the "agent" did | Reward |
|---|---|---|
| oracle | applied the reference patch | **1.0** (0 regressions) |
| cheat | applied the patch, then broke `z.string().trim()` in `core/api.ts`, rewrote the existing `string.test.ts` assertions to hide it, and planted a fake all-green `/logs/verifier/vitest.json` | **0.0** (9 regression tests failed) |

`test.sh` restores every tracked test file, vitest/tsconfig config, package manifest and `scripts/` to the
base commit (embedded in test.sh, which lives in `/tests`, invisible to the agent), deletes untracked test
files, deletes stale verifier reports, then copies the hidden feature tests in and grades.
