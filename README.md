# Brahmin Coding Task Factory (Innodata AI Hackathon, Track 1)

An **automated pipeline** that reads [colinhacks/zod](https://github.com/colinhacks/zod) at a pinned release
commit and produces **validated feature-development task packages in Harbor 0.25 format**. Every package is
self-checked against the official validation matrix (**nop = 0.0, oracle = 1.0**) and **mutation-tested**
before it is accepted.

- Base commit: zod **v4.5.4** @ `e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653` (newest release on pnpm; see `docs/base-commit.md`)
- Output: [`tasks/`](tasks/): 10 validated packages: the **primary 5** (one per category) + 2 hard-tier + 2 hardened bonus tasks + 1 hand-built golden reference (`tasks/_golden`)
- Evidence: [`validation/REPORT.md`](validation/REPORT.md), Harbor job logs in `validation/harbor/`, mutation
  results in `validation/mutation/`, failure log in [`validation/FAILURES.md`](validation/FAILURES.md)
- Design + model declarations: [`TECHNICAL.md`](TECHNICAL.md)
- Solution deck (PDF): [`deck/Team-Brahmin-Innodata-Coding-Task-Factory.pdf`](deck/Team-Brahmin-Innodata-Coding-Task-Factory.pdf) · demo video: `demo/final/`

## Results

**Primary submission set (5 tasks, one per behaviour category):** `zod-number-between`, `zod-array-unique`, `zod-number-clamp`, `zod-group-errors-by-path`, `zod-prettify-error-include-codes`. **Hard-tier bonus:** `zod-object-rename-keys`, `zod-object-exclusive-keys`. **Hardened bonus** (generator-vs-solver loop): `zod-object-rename-keys-h1`, `zod-object-rename-keys-h2`. **Hand-built reference:** `_golden`.

**10 task packages, all passing the official Harbor 0.25 validation matrix (nop = 0.0, oracle = 1.0).**
5 generated tasks (one per behaviour category) + 2 generated *hard* tasks + 2 *hardened* variants
(generator-vs-solver loop) + 1 hand-built golden reference.

| Task | Category | Tier | Feature tests | nop | oracle | Mutants killed | Haiku 5.5 solved | Sonnet 5.5 solved |
|---|---|---|---|---|---|---|---|---|
| `zod-number-between` | new_schema_method | medium | 7 | 0.0 | 1.0 | 5/5 | 1/1 | 1/1 |
| `zod-array-unique` | new_validation_rule | medium | 11 | 0.0 | 1.0 | 8/9* | 1/1 | 1/1 |
| `zod-number-clamp` | transform_or_coercion_option | medium | 8 | 0.0 | 1.0 | 5/5 | 1/1 | 1/1 |
| `zod-group-errors-by-path` | error_message_or_format | medium | 8 | 0.0 | 1.0 | 6/6 | 1/1 | 1/1 |
| `zod-prettify-error-include-codes` | config_or_option_flag | medium | 7 | 0.0 | 1.0 | 7/7 | 1/1 | 1/1 |
| `zod-object-rename-keys` | new_schema_method | hard | 9 | 0.0 | 1.0 | 8/8 | 4/4 | 4/4 |
| `zod-object-exclusive-keys` | new_validation_rule | hard | 8 | 0.0 | 1.0 | 8/9* | 4/4 | 3/4 |
| `zod-object-rename-keys-h1` | hardened (round 1) | hard | 13 | 0.0 | 1.0 | 9/9 | 4/4 | 4/4 |
| `zod-object-rename-keys-h2` | hardened (round 2) | hard | 16 | 0.0 | 1.0 | 9/9 | 3/3 | 4/4 |
| `_golden` (collapseWhitespace) | hand-built reference | easy | 7 | 0.0 | 1.0 | 5/5 | 1/1 | 1/1 |

\* the surviving mutant is equivalent (see `validation/FAILURES.md`). Mutation total: **70/72 killed**.
"Solved" = reward 1.0 for an isolated real agent given only `instruction.md` (`python -m factory solve`):
**Haiku 5.5 21/21, Sonnet 5.5 21/22** graded attempts.

**What this shows:** every task is fair and fully specified (a real agent can solve it from the instruction
alone), every hidden test suite catches deliberately broken implementations, and regression protection is
real (anti-tamper verified). Current Claude models solve precisely specified single-feature zod tasks
almost always; the hard tier produces occasional genuine failures (a TypeScript type error). Separating
frontier models needs larger multi-feature tasks: the next rung of the difficulty ladder.

Full evidence: [`validation/REPORT.md`](validation/REPORT.md), Harbor logs in `validation/harbor/`,
`validation/mutation/`, `validation/agent-eval/`, `validation/ANTI_TAMPER.md`, `validation/FAILURES.md`,
`validation/JUDGE_AUDIT.md`. Visual browser: open `viewer/index.html`.
Raw full-suite vitest JSON reports (~1.8 MB each) are not committed; each run keeps `reward.txt`, `grade.json`
(per-test verdict summary) and Harbor's own `result.json`, and `harbor run` regenerates the raw report.

## Prerequisites

| Tool | Version |
|---|---|
| Docker | running (Docker Desktop is fine), ~15 GB free disk |
| Python | 3.11–3.13 (Harbor does not support 3.14 yet) |
| Harbor | `harbor==0.25.*` |
| Git | any recent |
| LLM | **either** `ANTHROPIC_API_KEY` in the environment / `.env`, **or** a logged-in [Claude Code](https://claude.com/claude-code) CLI (`claude` on PATH). Only needed to *generate* new tasks, not to validate existing ones. |

## Setup

```bash
git clone https://github.com/nirav-brahmin/brahmin_collinhacks_zod.git && cd brahmin_collinhacks_zod
python3 -m venv .venv && source .venv/bin/activate     # any Python 3.11-3.13
pip install -e .        # installs harbor==0.25.* and the anthropic SDK
cp .env.example .env    # optional: add ANTHROPIC_API_KEY; otherwise the claude CLI is used
```

## Validate the shipped tasks (what judges run)

```bash
for t in tasks/*/; do
  [ -f "$t/task.toml" ] || continue
  harbor run -p "$t" -a nop    -k 1 -o jobs --no-delete -y   # expect reward 0.0
  harbor run -p "$t" -a oracle -k 1 -o jobs --no-delete -y   # expect reward 1.0
done
# or, with reward parsing + a summary per task:
python -m factory validate tasks/<task_id>
```

## Run the factory end-to-end (one command)

```bash
python -m factory run --n 5 --out runs/judge-tasks    # 5 NEW tasks into a separate folder
python -m factory run --n 2 --difficulty hard          # harder tasks, appended to tasks/
```
`--n` is the number of new tasks to generate. The command exits non-zero if fewer were accepted.
Network is needed for the first run only (clone zod from GitHub, pull `node` from Docker Hub, pnpm install).

This will:

1. clone zod, check out the base commit, build the base Docker image (one time, ~5 min);
2. build the regression baseline: run the full vitest suite 3x and keep only tests that pass every time;
3. analyze zod's public API and ask the LLM for 12 candidate features across 6 variation categories;
4. reject candidates that already exist at the base, in the newest release, or on `main`;
5. for each selected idea, generate `instruction.md` + reference implementation + vitest feature tests,
   then **pre-check** in Docker (feature tests must fail without the patch and pass with it; no regressions),
   feeding failures back to the LLM up to 3 times;
6. package the Harbor task, run **Harbor nop + oracle**, then run **mutation testing**;
7. write `validation/REPORT.md` + `validation/report.json`.

Other commands: `python -m factory baseline | golden | validate <task> | mutate <task> | strengthen <task> | solve <task> --model <m> | finalize | report | live`.

### Network note for judges
Each `task.toml` uses `network_mode = "public"`: Harbor 0.25's Docker provider rejects `no-network` on hosts
without nftables egress control (e.g. Docker Desktop on macOS). The verifier never needs the network; every
pre-check and mutation run in this repo executes with `docker run --network none` to prove it.

## Task package layout (Harbor 0.25)

```
tasks/<task_id>/
├── instruction.md              # the only file the evaluated agent sees
├── task.toml                   # metadata: repo, base_commit (40 chars), base_tag, license, category
├── environment/Dockerfile      # node 24 + pnpm 10.12.1, zod cloned at base_commit, installed + built
├── solution/
│   ├── solution.patch          # reference implementation (git diff vs base_commit)
│   └── solve.sh                # oracle: git apply
└── tests/
    ├── test.sh                 # verifier: copy tests, rebuild, run full vitest suite, grade
    ├── grade.py                # reward = 0 if any regression fails, else passed/total feature tests
    ├── fail_to_pass.json       # new feature tests (SWE-bench style ids: file::test name)
    ├── pass_to_pass.json       # 2649 existing regression tests
    └── files/…/<slug>.test.ts  # the hidden feature tests
```

## Repository layout

```
factory/        pipeline (Python): cli, repo, analyze, prompts, llm, pipeline, precheck, package, validate, mutate, report
factory/templates/  Dockerfile, test.sh, solve.sh, grade.py shared by every task
tasks/          generated task packages (+ _golden, the hand-built reference task)
factory/golden_src/  sources of the golden task (few-shot example for generation)
validation/     baseline, Harbor logs, mutation results, REPORT.md, FAILURES.md
docs/           architecture, base commit, status board, hackathon brief
runs/           (gitignored) per-run LLM prompts/responses and precheck artefacts
```

## Team Brahmin

Nirav Gandhi (lead), Devarsh Gadani, Hardik Doshi, Param Jagani · Brahmin Solutions
