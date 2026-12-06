# Judge simulation (fresh copy, README followed from zero)

Script: `validation/judge_sim.sh <empty-dir>`. It copies the repo as a judge receives it (no `.venv`,
no `workspace/`, no `runs/`, no `.env`, no git metadata), creates a fresh Python 3.12 venv, installs with
`pip install -e .`, runs the official Harbor matrix on a shipped task, then runs the factory end-to-end.

## Run 1: Sun 6 Dec 2026, 11:09-11:25 IST (macOS, Docker Desktop 29.4, 10 CPU / 8 GB)

| Step | Result |
|---|---|
| setup (`venv` + `pip install -e .`) | ok in 3 s, harbor 0.25.0 |
| `harbor run -p tasks/zod-number-clamp -a nop` | reward **0.0** (2 min 05 s) |
| `harbor run -p tasks/zod-number-clamp -a oracle` | reward **1.0** (2 min 04 s) |
| `python -m factory run --n 1 --out runs/judge-tasks` (fresh zod clone, baseline, ideate, generate, pre-check, Harbor, mutation) | exit 0 in 706 s; 1 task accepted on attempt 1, nop 0.0 / oracle 1.0, 8/9 mutants killed |

Findings fixed after run 1:
- the script's reward lookup searched job folders by agent name, which Harbor does not use (Harbor itself
  was correct; the log showed `Mean: 0.000` / `Mean: 1.000`). The script now uses one job folder per agent.
- with `--out` pointing at an empty folder, ideation did not know about the tasks already shipped in
  `tasks/` and re-proposed `zod-array-unique`. `run()` now treats shipped tasks as taken too.

## Run 2 (confirmation, after fixes): Sun 6 Dec 2026, 11:29-11:42 IST

| Step | Result |
|---|---|
| setup | ok in 3 s, harbor 0.25.0 |
| Harbor nop on `tasks/zod-number-clamp` | reward **0.0** |
| Harbor oracle on `tasks/zod-number-clamp` | reward **1.0** |
| `python -m factory run --n 1 --out runs/judge-tasks` | exit 0 in 653 s; **new** task `zod-string-truncate` (not among shipped tasks) accepted on attempt 1, nop 0.0 / oracle 1.0 |
