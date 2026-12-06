# Team learnings: Innodata hackathon (5–6 Dec 2026)

Per-agent notes, written as we go. These feed our long-term memory for future weekend projects.

## Sol (orchestrator)
- Critical path first: one hand-built golden task through the *real* validator before writing any generator.
  Every later module was developed against a known-green reference.
- Read the installed tool, not the docs: Harbor 0.25's real defaults (separate verifier, no-network
  rejection on Docker Desktop) differed from what the docs/pack implied.
- "Free" is a design constraint, not a blocker: the headless Claude Code CLI works as an LLM backend.

## Atlas (backend / generation)
- Never let an LLM write unified diffs. Exact find/replace edits + `git diff` = patches that always apply.
- Check the repo's own tooling before pinning a commit: zod changed package managers between minor versions.
- Large stable context (repo source) goes first so it can be cached; volatile instructions last.

## Vera (QA / validation)
- A regression baseline is a statistic, not a single run: run it several times under load and quarantine
  anything unstable. Timing assertions and bundle builds were the flaky ones.
- Count each test id once across vitest projects (runtime, compile mode, typecheck), and require all of them
  to pass.
- Mutation kill rates lie if build failures count as kills; report them separately.

## Kai (docs / UX)
- Write docs as the AI first-pass scorer will read them: explicit keywords (Harbor 0.25, nop 0.0,
  oracle 1.0, mutation testing, base commit) near the top.
- Tables over prose for decisions; every decision row carries its "why".

## Night 1 retro (5–6 Dec, 21:45 → 02:30)
- **Reviews pay off:** independent Vera/Atlas reviews found real holes we were blind to: grader tampering, `--n` semantics making a judge's run produce 0 tasks, and the solver being able to see answers. Run reviews *before* quoting numbers.
- **Isolation is part of the measurement:** an agent evaluation is only valid if the agent provably cannot read solutions (temp dir outside repo, no settings/CLAUDE.md, home dir denied, verified with a probe).
- **Evidence must never read stale files:** delete outputs before each run; classify apply/build/infra failures separately; invalid mutants are not kills.
- **"Hard" must be measured, not requested:** prompting for difficulty gave 60-line patches; real agents (Haiku/Sonnet 5.5) solved them. Multi-sample scoring shows hard-tier failures are rare (~1 in 6) and random, not model-separating.
- **Shared mutable state needs a lock:** two processes editing one checkout can silently mix patches.
- **Honesty over polish:** every manual clarification and failure is in validation/FAILURES.md.
