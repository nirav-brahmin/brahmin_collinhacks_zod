# Live recording (Sun 6 Dec 2026)

Real end-to-end run captured line by line with real timestamps (`demo/capture_live.py`), replayed as video:

| Clip | What happened (real time) | Replay speed |
|---|---|---|
| `1-live-factory-run.mp4` | 12:25:58 → 12:39:32: `python -m factory run --n 1` ideated 12 ideas, novelty gate kept 5, generated **zod-object-nullable-keys**, offline pre-check OK on attempt 1, Harbor nop 0.0 / oracle 1.0, mutants 6/8 → ACCEPTED | 20× |
| `2-live-harbor-nop.mp4` | 12:39:3x: `harbor run -a nop` on that new task → **Mean 0.000** (2 min 22 s real) | 8× |
| `3-live-harbor-oracle.mp4` | 12:41:54: `harbor run -a oracle` → **Mean 1.000** (2 min 17 s real) | 8× |
| `live-recording-all.mp4` | the three clips joined (44 s) | |

`silent/` has the same clips without narration. The raw timestamped captures are the `live-*.json` files.
