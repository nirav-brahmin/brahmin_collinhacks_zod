# Deck content (paste into the organizer template, export PDF ≤ 5 MB)

1. **Team Brahmin** · Challenge 01: Coding Task Factory · Leader: Nirav Gandhi · Members: Devarsh Gadani, Hardik Doshi, Param Jagani
2. **Primary submission (5 tasks, 1 per category):** `between()` new schema method · `unique()` new validation rule · `clamp()` transform · `groupErrorsByPath()` error format · `prettifyError({ includeCodes })` option flag. All Harbor nop 0.0 / oracle 1.0. Bonus: 2 hard + 2 hardened tasks + golden reference.
   **Brief:** An automated factory that turns zod v4.5.4 (TypeScript) into Harbor 0.25 feature-development tasks: requirement doc, reference patch, hidden vitest tests, fail_to_pass/pass_to_pass. Every package self-validates (nop 0.0 / oracle 1.0) and is mutation-tested before it ships.
3. **USP:** Self-verifying (offline pre-check + official Harbor matrix + mutation testing) · real variation (6 behaviour categories, max 1 task each) · novelty gate against newer releases and main · flake-quarantined regression baseline (2,649 stable tests) · runs free on a Claude Code subscription or the Anthropic API.
4. **Features:** repo analyzer · LLM ideation + novelty gate · generator with exact find/replace edits (patches always apply) · Docker pre-check with self-repair loop · Harbor packager · validation matrix runner · deterministic mutation tester · Markdown/JSON report + static viewer.
5. **Process flow:** insert `deck/architecture.png`.
6. **Wireframe:** screenshot of viewer/index.html + a CLI run.
7. **Architecture:** insert `deck/harbor-trial.png`.
8. **Technologies:** Python 3.12 · Harbor 0.25.0 · Docker · Git · Node 24 + pnpm 10.12.1 + vitest 4 + tsc · Claude Opus 5.5 via Claude Code CLI / Anthropic SDK.
9. **Cost:** generation runs on a Claude Code subscription (no extra API spend); validating a task takes about 5 min of local Docker time and costs nothing.
10. **Deliverables + results:** 10 tasks all nop 0.0 / oracle 1.0 · mutation 70/72 killed · isolated real agents: Haiku 5.5 21/21, Sonnet 5.5 21/22 solved · anti-tamper proof · GitHub repo · validation/REPORT.md · Harbor logs · mutation results · FAILURES.md · TECHNICAL.md · demo video.
11. Thank you · repo link · team.
