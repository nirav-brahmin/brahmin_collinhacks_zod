# Base commit

| Field | Value |
|---|---|
| Repo | https://github.com/colinhacks/zod |
| Tag | v4.5.4 |
| Commit | e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653 |
| Node | 24 (`.nvmrc`) |
| Package manager | pnpm 10.12.1 (`packageManager` field) |
| Baseline | 7847/7847 vitest assertions pass (765 suites), offline, 58 s |

Why not the newest tag (v4.6.7)? From v4.6.0 zod replaced pnpm with the "nub" package manager.
The official guide specifies `pnpm install && pnpm build` + vitest, so we pin the newest release that
still uses pnpm. Novelty is checked against v4.5.4, the newest tag and origin/main.
