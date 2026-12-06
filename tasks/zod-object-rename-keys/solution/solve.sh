#!/bin/bash
# Oracle: apply the reference implementation patch to zod at the base commit.
set -euo pipefail
cd /app/zod
git apply --whitespace=nowarn /solution/solution.patch
echo "solution.patch applied"
