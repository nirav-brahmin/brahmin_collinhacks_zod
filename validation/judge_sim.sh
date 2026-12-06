#!/bin/bash
# Judge simulation: copy the repo as a judge would get it (no venv, no workspace, no runs, no .env),
# follow README exactly in a clean folder, record timings and results.
set -uo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
SIM="${1:?usage: judge_sim.sh <empty-dir>}"
mkdir -p "$SIM" && cd "$SIM"
rsync -a --exclude .venv --exclude workspace --exclude runs --exclude .env --exclude .git \
  --exclude innodata-hackathon-pack --exclude innodata-hackathon-pack.zip --exclude __pycache__ "$SRC/" repo/
cd repo
t0=$(date +%s)
uv venv -q -p 3.12 .venv && source .venv/bin/activate && uv pip install -q -e . || { echo "STEP setup FAILED"; exit 1; }
echo "STEP setup ok ($(( $(date +%s)-t0 ))s) harbor=$(harbor --version)"
t=tasks/zod-number-clamp
for a in nop oracle; do
  harbor run -p "$t" -a $a -k 1 -o "jobs-$a" --no-delete -y > "harbor-$a.log" 2>&1
  r=$(find "jobs-$a" -name reward.txt | head -1 | xargs cat 2>/dev/null)
  echo "STEP harbor $a reward=${r:-none}"
done
t1=$(date +%s)
python -m factory run --n 1 --out runs/judge-tasks > factory-run.log 2>&1; rc=$?
echo "STEP factory run --n 1 exit=$rc ($(( $(date +%s)-t1 ))s)"
grep -E "ACCEPTED|WARNING|failed" factory-run.log | cut -c1-200
