# Judge audit

| Criterion | Weight | Pass | Warn | Fail |
|---|---|---|---|---|
| Working implementation | 25% | 5 | 0 | 0 |
| Accuracy & validation | 25% | 23 | 0 | 0 |
| Meaningful variation | 20% | 2 | 0 | 0 |
| Originality & engineering | 15% | 12 | 1 | 0 |
| Practical impact & clarity | 15% | 8 | 0 | 0 |
| Rules compliance | 0% | 63 | 0 | 0 |

## Not passing

- **WARN** [Originality & engineering] zod-object-rename-keys-h1: mutation kill rate 1.0 (4 of 9 by tests, 0 invalid) — `validation/mutation/zod-object-rename-keys-h1.json`

## All checks

| Criterion | Status | Check | Evidence |
|---|---|---|---|
| Rules compliance | PASS | at least 5 generated task packages (7 + 2 hardened variants) | `tasks/` |
| Rules compliance | PASS | _golden: all 5 Harbor parts present | `tasks/_golden` |
| Rules compliance | PASS | _golden: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | _golden: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | _golden: license recorded | `task.toml` |
| Rules compliance | PASS | _golden: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | _golden: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-array-unique: all 5 Harbor parts present | `tasks/zod-array-unique` |
| Rules compliance | PASS | zod-array-unique: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-array-unique: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-array-unique: license recorded | `task.toml` |
| Rules compliance | PASS | zod-array-unique: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-array-unique: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-group-errors-by-path: all 5 Harbor parts present | `tasks/zod-group-errors-by-path` |
| Rules compliance | PASS | zod-group-errors-by-path: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-group-errors-by-path: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-group-errors-by-path: license recorded | `task.toml` |
| Rules compliance | PASS | zod-group-errors-by-path: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-group-errors-by-path: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-number-between: all 5 Harbor parts present | `tasks/zod-number-between` |
| Rules compliance | PASS | zod-number-between: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-number-between: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-number-between: license recorded | `task.toml` |
| Rules compliance | PASS | zod-number-between: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-number-between: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-number-clamp: all 5 Harbor parts present | `tasks/zod-number-clamp` |
| Rules compliance | PASS | zod-number-clamp: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-number-clamp: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-number-clamp: license recorded | `task.toml` |
| Rules compliance | PASS | zod-number-clamp: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-number-clamp: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-object-exclusive-keys: all 5 Harbor parts present | `tasks/zod-object-exclusive-keys` |
| Rules compliance | PASS | zod-object-exclusive-keys: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-object-exclusive-keys: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-object-exclusive-keys: license recorded | `task.toml` |
| Rules compliance | PASS | zod-object-exclusive-keys: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-object-exclusive-keys: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys: all 5 Harbor parts present | `tasks/zod-object-rename-keys` |
| Rules compliance | PASS | zod-object-rename-keys: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys: license recorded | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-object-rename-keys: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h1: all 5 Harbor parts present | `tasks/zod-object-rename-keys-h1` |
| Rules compliance | PASS | zod-object-rename-keys-h1: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h1: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h1: license recorded | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h1: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-object-rename-keys-h1: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h2: all 5 Harbor parts present | `tasks/zod-object-rename-keys-h2` |
| Rules compliance | PASS | zod-object-rename-keys-h2: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h2: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h2: license recorded | `task.toml` |
| Rules compliance | PASS | zod-object-rename-keys-h2: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-object-rename-keys-h2: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | zod-prettify-error-include-codes: all 5 Harbor parts present | `tasks/zod-prettify-error-include-codes` |
| Rules compliance | PASS | zod-prettify-error-include-codes: 40-char base_commit | `task.toml` |
| Rules compliance | PASS | zod-prettify-error-include-codes: repo is a compulsory repo (zod) | `task.toml` |
| Rules compliance | PASS | zod-prettify-error-include-codes: license recorded | `task.toml` |
| Rules compliance | PASS | zod-prettify-error-include-codes: Dockerfile builds the recorded base commit | `environment/Dockerfile` |
| Rules compliance | PASS | zod-prettify-error-include-codes: not a bug-fix task | `task.toml` |
| Rules compliance | PASS | all AI tools/models declared | `TECHNICAL.md §6` |
| Rules compliance | PASS | .env (keys) gitignored | `.gitignore` |
| Accuracy & validation | PASS | _golden: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/_golden/` |
| Accuracy & validation | PASS | _golden: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-array-unique: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-array-unique/` |
| Accuracy & validation | PASS | zod-array-unique: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-group-errors-by-path: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-group-errors-by-path/` |
| Accuracy & validation | PASS | zod-group-errors-by-path: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-number-between: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-number-between/` |
| Accuracy & validation | PASS | zod-number-between: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-number-clamp: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-number-clamp/` |
| Accuracy & validation | PASS | zod-number-clamp: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-object-exclusive-keys: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-object-exclusive-keys/` |
| Accuracy & validation | PASS | zod-object-exclusive-keys: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-object-rename-keys: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-object-rename-keys/` |
| Accuracy & validation | PASS | zod-object-rename-keys: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-object-rename-keys-h1: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-object-rename-keys-h1/` |
| Accuracy & validation | PASS | zod-object-rename-keys-h1: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-object-rename-keys-h2: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-object-rename-keys-h2/` |
| Accuracy & validation | PASS | zod-object-rename-keys-h2: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | zod-prettify-error-include-codes: Harbor nop=0.0 & oracle=1.0 (nop=0.0, oracle=1.0) | `validation/harbor/zod-prettify-error-include-codes/` |
| Accuracy & validation | PASS | zod-prettify-error-include-codes: regression list = final baseline (2649) | `tests/pass_to_pass.json` |
| Accuracy & validation | PASS | validation report present | `validation/REPORT.md` |
| Accuracy & validation | PASS | failure cases + manual fixes documented | `validation/FAILURES.md` |
| Accuracy & validation | PASS | verifier anti-tamper evidence | `validation/ANTI_TAMPER.md` |
| Meaningful variation | PASS | distinct categories: 5/7 | `task.toml` |
| Meaningful variation | PASS | tasks touch different file sets | `solution.patch` |
| Originality & engineering | PASS | _golden: mutation kill rate 1.0 (4 of 5 by tests, 0 invalid) | `validation/mutation/_golden.json` |
| Originality & engineering | PASS | zod-array-unique: mutation kill rate 0.889 (7 of 9 by tests, 0 invalid) | `validation/mutation/zod-array-unique.json` |
| Originality & engineering | PASS | zod-group-errors-by-path: mutation kill rate 1.0 (4 of 6 by tests, 0 invalid) | `validation/mutation/zod-group-errors-by-path.json` |
| Originality & engineering | PASS | zod-number-between: mutation kill rate 1.0 (4 of 5 by tests, 0 invalid) | `validation/mutation/zod-number-between.json` |
| Originality & engineering | PASS | zod-number-clamp: mutation kill rate 1.0 (5 of 5 by tests, 0 invalid) | `validation/mutation/zod-number-clamp.json` |
| Originality & engineering | PASS | zod-object-exclusive-keys: mutation kill rate 0.889 (6 of 9 by tests, 0 invalid) | `validation/mutation/zod-object-exclusive-keys.json` |
| Originality & engineering | PASS | zod-object-rename-keys: mutation kill rate 1.0 (5 of 8 by tests, 0 invalid) | `validation/mutation/zod-object-rename-keys.json` |
| Originality & engineering | WARN | zod-object-rename-keys-h1: mutation kill rate 1.0 (4 of 9 by tests, 0 invalid) | `validation/mutation/zod-object-rename-keys-h1.json` |
| Originality & engineering | PASS | zod-object-rename-keys-h2: mutation kill rate 1.0 (5 of 9 by tests, 0 invalid) | `validation/mutation/zod-object-rename-keys-h2.json` |
| Originality & engineering | PASS | zod-prettify-error-include-codes: mutation kill rate 1.0 (4 of 7 by tests, 0 invalid) | `validation/mutation/zod-prettify-error-include-codes.json` |
| Originality & engineering | PASS | isolated real-agent evaluations: 20 (of 20) | `validation/agent-eval/` |
| Originality & engineering | PASS | pipeline unit tests | `tests/test_factory.py` |
| Originality & engineering | PASS | mutation-guided test strengthening | `factory/strengthen.py` |
| Working implementation | PASS | one-command run documented | `README.md` |
| Working implementation | PASS | validation commands documented | `README.md` |
| Working implementation | PASS | dependencies declared | `pyproject.toml` |
| Working implementation | PASS | .env.example present | `.env.example` |
| Working implementation | PASS | fresh-clone judge simulation recorded | `validation/JUDGE_SIM.md` |
| Practical impact & clarity | PASS | README.md present | `README.md` |
| Practical impact & clarity | PASS | TECHNICAL.md present | `TECHNICAL.md` |
| Practical impact & clarity | PASS | docs/architecture.md present | `docs/architecture.md` |
| Practical impact & clarity | PASS | viewer/index.html present | `viewer/index.html` |
| Practical impact & clarity | PASS | demo/script.md present | `demo/script.md` |
| Practical impact & clarity | PASS | deck/content.md present | `deck/content.md` |
| Practical impact & clarity | PASS | key judging keywords in README intro | `README.md` |
| Practical impact & clarity | PASS | form texts within 1024 chars [902, 564] | `docs/submission-text.md` |
