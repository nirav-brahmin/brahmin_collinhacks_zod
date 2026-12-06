"""TaskSpec -> Harbor 0.25 task folder.

Layout written:
  <task>/instruction.md
  <task>/task.toml
  <task>/environment/Dockerfile
  <task>/solution/solve.sh + solution.patch
  <task>/tests/test.sh + grade.py + fail_to_pass.json + pass_to_pass.json + files/<repo paths>
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import config
from .models import TaskSpec


def _toml_str(s: str) -> str:
    return json.dumps(s)  # JSON string escaping is valid TOML basic-string escaping


def task_toml(spec: TaskSpec) -> str:
    return f"""schema_version = "1.4"
artifacts = []

[task]
name = "brahmin/{spec.id}"
version = "1.0.0"
description = {_toml_str(spec.summary)}
authors = [{{ name = "Team Brahmin" }}]
keywords = ["zod", "typescript", "feature", {_toml_str(spec.category)}]

[metadata]
repo = "{config.REPO_URL}"
base_commit = "{config.BASE_COMMIT}"
base_tag = "{config.BASE_TAG}"
license = "{config.LICENSE}"
category = {_toml_str(spec.category)}
title = {_toml_str(spec.title)}
difficulty = {_toml_str(spec.difficulty)}
language = "typescript"
test_runner = "vitest"
generated_by = "brahmin-innodata-task-factory"

[verifier]
timeout_sec = 1200.0
environment_mode = "shared"

[agent]
timeout_sec = 1800.0

[environment]
# "no-network" needs nftables egress control that Docker Desktop kernels lack (Harbor
# rejects the task there). Tests are proven offline separately: every precheck / mutation
# run uses `docker run --network none`. Build-time network is only used to clone zod.
network_mode = "public"
build_timeout_sec = 1800.0
cpus = 2
memory_mb = 4096
"""


def install_harness(d: Path) -> None:
    """(Re)install the shared harness files into a task folder."""
    (d / "environment").mkdir(parents=True, exist_ok=True)
    shutil.copy(config.TEMPLATES / "Dockerfile", d / "environment" / "Dockerfile")
    shutil.copy(config.TEMPLATES / "solve.sh", d / "solution" / "solve.sh")
    (d / "tests" / "test.sh").write_text(
        (config.TEMPLATES / "test.sh").read_text().replace("__BASE_COMMIT__", config.BASE_COMMIT))
    shutil.copy(config.TEMPLATES / "grade.py", d / "tests" / "grade.py")
    for sh in (d / "solution" / "solve.sh", d / "tests" / "test.sh", d / "tests" / "grade.py"):
        sh.chmod(0o755)


def write_task(spec: TaskSpec, out_dir: Path | None = None) -> Path:
    if len(config.BASE_COMMIT) != 40:
        raise ValueError("base_commit must be a full 40-char sha")
    if not spec.fail_to_pass or not spec.pass_to_pass:
        raise ValueError(f"{spec.id}: fail_to_pass and pass_to_pass must be non-empty")
    d = out_dir or (config.TASKS_DIR / spec.id)
    if d.exists():
        shutil.rmtree(d)
    (d / "environment").mkdir(parents=True)
    (d / "solution").mkdir()
    (d / "tests" / "files").mkdir(parents=True)

    (d / "instruction.md").write_text(spec.instruction_md.rstrip() + "\n")
    (d / "task.toml").write_text(task_toml(spec))

    (d / "solution" / "solution.patch").write_text(spec.solution_patch)

    install_harness(d)
    for rel, content in spec.feature_test_files.items():
        p = d / "tests" / "files" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    (d / "tests" / "fail_to_pass.json").write_text(json.dumps(spec.fail_to_pass, indent=1))
    (d / "tests" / "pass_to_pass.json").write_text(json.dumps(spec.pass_to_pass, indent=0))
    for sh in (d / "solution" / "solve.sh", d / "tests" / "test.sh", d / "tests" / "grade.py"):
        sh.chmod(0o755)
    return d
