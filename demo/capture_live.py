"""Run a command and record every output line with its real timestamp (for an honest replay video).

  .venv/bin/python demo/capture_live.py demo/logs/live-run.json -- python -m factory run --n 1 --out runs/demo-live
"""
import json, subprocess, sys, time
out, cmd = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
t0, lines = time.time(), []
p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                     env={**__import__("os").environ, "PYTHONUNBUFFERED": "1", "COLUMNS": "110"})
for line in p.stdout:
    lines.append({"t": round(time.time() - t0, 2), "line": line.rstrip("\n")})
    print(line, end="", flush=True)
p.wait()
json.dump({"cmd": " ".join(cmd), "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t0)),
           "seconds": round(time.time() - t0, 1), "exit": p.returncode, "lines": lines}, open(out, "w"), indent=1)
