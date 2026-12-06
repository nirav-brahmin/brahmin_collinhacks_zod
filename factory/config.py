"""Pinned constants. Change the base here and everything downstream follows."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = "https://github.com/colinhacks/zod"
BASE_TAG = "v4.5.4"  # newest release still on pnpm (v4.6+ moved to "nub"); guide specifies pnpm
BASE_COMMIT = "e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653"
BASE_IMAGE = "brahmin/zod-base:v4.5.4"
LICENSE = "MIT"
WORKSPACE = ROOT / "workspace" / "zod"
TASKS_DIR = ROOT / "tasks"
RUNS_DIR = ROOT / "runs"
VALIDATION_DIR = ROOT / "validation"
TEMPLATES = Path(__file__).resolve().parent / "templates"
BASELINE_DIR = ROOT / "validation" / "baseline"
# feature tests live next to zod's own classic tests
FEATURE_TEST_DIR = "packages/zod/src/v4/classic/tests"
MODEL = "claude-opus-5-5"
FAST_MODEL = "claude-sonnet-5-5"
