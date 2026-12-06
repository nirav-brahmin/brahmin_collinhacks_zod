# Pre-submission regression check — 2026-12-06 (12:05-12:24)

**Verdict: PASS (ready to submit).** All 7 checks pass. One privacy decision and two housekeeping items are below.
Last full validation: `finalize` at 10:10-11:09. Base commit `e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653` (zod v4.5.4).

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | `pytest tests -q` | PASS | 9 passed in 0.04s |
| 2a | `tests/test.sh` == template with `__BASE_COMMIT__` replaced | PASS | 10/10 tasks byte-identical |
| 2b | `grade.py`, `solve.sh`, `Dockerfile` == templates | PASS | 10/10 byte-identical |
| 2c | `pass_to_pass.json` == `validation/baseline/pass_to_pass.json` | PASS | 10/10 byte-identical |
| 2d | every fail_to_pass id points at a file under `tests/files/` | PASS | 87 ids (7-16 per task), 0 missing |
| 2e | `task.toml` parses; `metadata.base_commit` is 40 hex and == `config.BASE_COMMIT` | PASS | 10/10 |
| 3a | `validation/harbor/<task>/matrix.json`: nop 0.0, oracle 1.0 | PASS | 10/10; each `reward.txt` matches the value in matrix |
| 3b | job timestamps are from 2026-12-06 (after the grader fix) | PASS | runs 10:10:48 (_golden) to 11:03:20 (prettify) |
| 3c | no task file newer than its Harbor run | PASS | newest file in any task: 10:10:48.8 (`pass_to_pass.json`, written by finalize). Earliest job dir (_golden nop) created 10:10:50.7. Templates last changed 10:05:22. Nothing under `tasks/` or `factory/templates/` changed after 11:09 |
| 4 | `python -m factory audit` | PASS | 0 FAIL. Pass/Warn: Working impl 5/0, Accuracy 23/0, Variation 2/0, Originality 12/1, Impact 8/0, Rules 63/0 |
| 5a | Live Harbor: zod-number-between | PASS | nop **0.0** (`/tmp/presubmit-jobs/2026-12-06__12-12-18`), oracle **1.0** (`2026-12-06__12-16-19`) |
| 5b | Live Harbor: zod-prettify-error-include-codes | PASS | nop **0.0** (`2026-12-06__12-18-50`), oracle **1.0** (`2026-12-06__12-21-17`) |
| 5c | leftover containers | PASS | `docker ps -a` identical before and after; Harbor tore down its env containers itself |
| 6 | `git add --dry-run .` excludes `.env`, `workspace/`, `runs/`, `jobs/`, `.venv`, `vitest.json` | PASS | 744 files, **23.49 MB**; 0 forbidden paths (only `.env.example`, which has an empty key) |
| 7 | secret scan of files that would be committed | PASS | 0 hits for `sk-ant`, a non-empty `ANTHROPIC_API_KEY=`, password, or token/secret/api-key values, `ghp_`, `AKIA`, `xox` |
| 7b | personal email scan (`[company domain]`) | **DECIDE** | 2 files; see Issue 1 |

## Issues and fixes

1. **Team emails would be committed (privacy decision).**
   - `docs/hackathon/02-event-dashboard-and-links.md` lines 84-87: four full team email addresses (redacted here).
   - `CLAUDE.md` line 182: team names plus "(all [company domain])". This is the domain only, not full addresses.
   - Fix: if the repo will be public, remove the email column from that docs table, or add `docs/hackathon/` to `.gitignore`. Also consider whether `CLAUDE.md` (internal agent notes) should ship at all.
2. **Absolute local paths in 144 committed files.** Examples: `validation/harbor/*/matrix.json` (`job_dir`, `reward_file`, `command`) and agent-eval logs. These expose the local username `/Users/devarsh` but no secrets. Fix (optional): leave as provenance, or rewrite them to repo-relative paths in a later factory change. Do not hand-edit the validation evidence.
3. **`demo/build/` intermediate media is 14.4 MB** of the 23.5 MB total (`.aiff`/`.mp4` chunks). `demo/walkthrough.mp4` (5.7 MB) is the deliverable. Fix (optional): add `demo/build/` to `.gitignore` to halve the repo size.
4. **Audit WARN (known, not a fail):** `zod-object-rename-keys-h1` mutation kill rate 1.0, but only 4 of 9 mutants were killed by tests. Already recorded in `validation/mutation/zod-object-rename-keys-h1.json`.
5. **Notes (no action needed):**
   - `python -m factory audit` rewrites `validation/JUDGE_AUDIT.md` (mtime 12:12:06 came from this check).
   - Each `harbor run` prints `fatal: bad revision 'HEAD'` because the repo has no commits yet. It is harmless: rewards were correct. It goes away after the first commit.


**Resolution:** `docs/hackathon/` and `CLAUDE.md` are excluded from the public repository (`.gitignore`).
