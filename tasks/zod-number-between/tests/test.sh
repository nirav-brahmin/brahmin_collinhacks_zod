#!/bin/bash
# Harbor verifier: restore the test harness to the base commit, copy the hidden feature tests in,
# rebuild zod, run the full vitest suite offline, grade. Always writes /logs/verifier/reward.txt.
BASE=e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653
mkdir -p /logs/verifier
rm -f /logs/verifier/vitest.json /logs/verifier/grade.json /logs/verifier/reward.txt
cd /app/zod || { echo 0 > /logs/verifier/reward.txt; exit 0; }
export CI=1 HUSKY=0

# anti-tamper: existing tests, vitest/ts configs, package manifests and test setup scripts are reset to
# the base commit, and untracked test files are removed, so an agent cannot weaken the regression suite
mapfile -t HARNESS < <(git ls-files -- '*.test.ts' '*.test.tsx' '*.test-d.ts' 'vitest*' '**/vitest*' \
  'package.json' '**/package.json' 'pnpm-lock.yaml' 'pnpm-workspace.yaml' 'tsconfig*.json' '**/tsconfig*.json' 'scripts/')
git checkout -q "$BASE" -- "${HARNESS[@]}" 2>/logs/verifier/restore.log || echo "harness restore failed (see restore.log)"
git ls-files --others --exclude-standard -- '*.test.ts' '*.test.tsx' 'vitest*' '**/vitest*' | xargs -r rm -f

cp -r /tests/files/. /app/zod/
# rebuild after copying (zod asserts build output is newer than src). Compile-only: zshy (tsc) + stub
# package.jsons; the package postbuild's `biome check` is skipped so style/lint rules never decide a reward.
# Type errors still fail: vitest runs tsc typecheck on the tests.
timeout 300 bash -c "(cd packages/zod && pnpm exec zshy --project tsconfig.build.json && pnpm exec tsx ../../scripts/write-stub-package-jsons.ts)" > /logs/verifier/build.log 2>&1 || echo "build failed (see build.log)"
timeout 900 pnpm exec vitest run --reporter=json --outputFile=/logs/verifier/vitest.json \
  > /logs/verifier/vitest.log 2>&1
echo "vitest exit code: $?"
python3 /tests/grade.py /logs/verifier/vitest.json /tests || echo 0 > /logs/verifier/reward.txt
echo "reward: $(cat /logs/verifier/reward.txt)"
exit 0
