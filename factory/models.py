"""Shared data model passed between pipeline stages."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class TaskSpec:
    id: str  # slug, e.g. "zod-collapse-whitespace"
    title: str
    category: str
    summary: str
    instruction_md: str
    solution_patch: str = ""
    feature_test_files: dict[str, str] = field(default_factory=dict)  # repo-relative path -> content
    fail_to_pass: list[str] = field(default_factory=list)
    pass_to_pass: list[str] = field(default_factory=list)
    difficulty: str = "medium"
    upstream_check: dict = field(default_factory=dict)
    attempts: int = 0

    def to_dict(self) -> dict:
        return asdict(self)
