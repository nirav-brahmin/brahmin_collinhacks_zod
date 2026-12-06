# Demo video script (target 4 min, screen recording + voice)

| Time | Screen | Say |
|---|---|---|
| 0:00–0:20 | README top | "We're Team Brahmin. This is a Coding Task Factory: it reads the zod TypeScript repo at a pinned release and automatically produces validated feature tasks in Harbor 0.25 format." |
| 0:20–0:50 | docs/architecture.md diagram | "Pipeline: baseline, analyze, LLM ideation across six behaviour categories, a novelty gate against later zod releases, generation, an offline Docker pre-check with self-repair, Harbor nop/oracle, then mutation testing." |
| 0:50–1:40 | terminal: `python -m factory run --n 5` (sped-up clip of runs/full-run-*.log) | "One command. Watch it ideate, reject ideas that already exist upstream, generate a task, fail a pre-check, feed the error back, and pass on the next attempt." |
| 1:40–2:20 | terminal: `harbor run -p tasks/<id> -a nop ...` then `-a oracle` | "This is the official validation matrix. Untouched repo: reward 0.0. Reference patch: reward 1.0." |
| 2:20–3:00 | viewer/index.html: stats, one task card, instruction tab, patch tab | "Each package: the instruction the agent sees, the reference patch, hidden vitest tests, and 2,655 regression tests." |
| 3:00–3:30 | viewer mutation tab | "We break every reference solution on purpose. The tests catch the broken versions, which proves they test behaviour, not just names." |
| 3:30–3:50 | validation/REPORT.md + FAILURES.md | "All evidence is in the repo, including every failure and how we fixed it." |
| 3:50–4:00 | team slide | "Thanks. Repo link is in the description." |

Recording tips: QuickTime → New Screen Recording; terminal font 16pt+; upload to YouTube as **Unlisted**.

## Shipped video
The final video is `demo/final/Brahmin-Coding-Task-Factory-demo-voice-Samantha-captioned.mp4` (narrated + captioned slides, built by `demo/final/build_narrated.py` + `add_captions.py`), with the live segment from `demo/live-recording/`. An earlier cut (`demo/build_video.py`) was generated from real artefacts only:
live captures of a real end-to-end run (`demo/logs/live-run.json`, Sun 6 Dec 12:25, 13 min 34 s, replayed 20x)
and of the official Harbor nop / oracle matrix on the task that run produced (`demo/logs/live-harbor-*.json`,
replayed 8x), plus the validation viewer, diagrams and results files. Narration: macOS `say` (Samantha).
