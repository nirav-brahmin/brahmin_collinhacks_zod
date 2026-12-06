"""Thin Claude API wrapper. Key comes from the environment (ANTHROPIC_API_KEY) or a gitignored .env."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

import shutil
import subprocess
import tempfile

from . import config

_client = None


def _load_dotenv() -> None:
    env = config.ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def client():
    global _client
    if _client is None:
        import anthropic
        _load_dotenv()
        _client = anthropic.Anthropic(max_retries=4, timeout=900)
    return _client


def backend() -> str:
    """'api' (Anthropic SDK, needs ANTHROPIC_API_KEY) or 'claude-cli' (headless Claude Code,
    uses the logged-in Claude Code subscription). Override with FACTORY_LLM."""
    _load_dotenv()
    forced = os.environ.get("FACTORY_LLM")
    if forced:
        return forced
    return "api" if os.environ.get("ANTHROPIC_API_KEY") else "claude-cli"


def _ask_cli(system_text: str, prompt: str, model: str, effort: str) -> tuple[str, dict]:
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("no ANTHROPIC_API_KEY and no `claude` CLI on PATH")
    with tempfile.TemporaryDirectory() as td:  # neutral cwd: no project CLAUDE.md is loaded
        sp = Path(td) / "system.md"
        sp.write_text(system_text)
        cmd = [exe, "-p", "--output-format", "json", "--tools", "", "--no-session-persistence",
               "--model", model, "--effort", effort, "--system-prompt-file", str(sp)]
        last = None
        for attempt in range(3):
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=td, timeout=3600)
            try:
                data = json.loads(r.stdout)
            except Exception:
                last = f"claude CLI exit {r.returncode}: {r.stdout[-500:]} {r.stderr[-500:]}"
                time.sleep(10 * (attempt + 1))
                continue
            if data.get("is_error"):
                last = f"claude CLI error: {str(data.get('result'))[:500]}"
                time.sleep(10 * (attempt + 1))
                continue
            u = data.get("usage") or {}
            meta = {"backend": "claude-cli", "model": model, "stop_reason": data.get("stop_reason"),
                    "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
                    "cache_read": u.get("cache_read_input_tokens"), "cache_write": u.get("cache_creation_input_tokens"),
                    "list_cost_usd": data.get("total_cost_usd"), "session_id": data.get("session_id")}
            return data.get("result") or "", meta
        raise RuntimeError(last)


def ask(system: str, prompt: str, *, context: str = "", model: str = config.MODEL, effort: str = "high",
        max_tokens: int = 64000, log_dir: Path | None = None, tag: str = "call") -> str:
    """One streamed request; returns concatenated text. Every prompt/response is logged.

    `context` (large, stable repo source) goes first in a cached system block so repeated
    generation/retry calls reuse it.
    """
    t0 = time.time()
    if backend() == "claude-cli":
        text, meta = _ask_cli((context + "\n\n" + system) if context else system, prompt, model, effort)
        meta["seconds"] = round(time.time() - t0, 1)
        if log_dir:
            log_dir.mkdir(parents=True, exist_ok=True)
            (log_dir / f"{tag}.prompt.md").write_text(f"# system\n{system}\n\n# user\n{prompt}")
            (log_dir / f"{tag}.response.md").write_text(text)
            (log_dir / f"{tag}.meta.json").write_text(json.dumps(meta, indent=2))
        if meta.get("stop_reason") == "max_tokens":
            raise RuntimeError(f"output truncated ({tag})")
        return text
    sys_blocks = []
    if context:
        sys_blocks.append({"type": "text", "text": context, "cache_control": {"type": "ephemeral"}})
    sys_blocks.append({"type": "text", "text": system})
    with client().beta.messages.stream(
        model=model,
        max_tokens=max_tokens,
        system=sys_blocks,
        output_config={"effort": effort},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        raise RuntimeError(f"model refused ({tag}): {msg.stop_details}")
    text = "".join(b.text for b in msg.content if b.type == "text")
    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / f"{tag}.prompt.md").write_text(f"# system\n{system}\n\n# user\n{prompt}")
        (log_dir / f"{tag}.response.md").write_text(text)
        (log_dir / f"{tag}.meta.json").write_text(json.dumps({
            "model": msg.model, "stop_reason": msg.stop_reason, "seconds": round(time.time() - t0, 1),
            "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens,
            "cache_read": getattr(msg.usage, "cache_read_input_tokens", None),
            "cache_write": getattr(msg.usage, "cache_creation_input_tokens", None),
            "request_id": msg._request_id}, indent=2))
    if msg.stop_reason == "max_tokens":
        raise RuntimeError(f"output truncated ({tag})")
    return text


def extract_json(text: str):
    m = re.search(r"```json\s*(.*?)```", text, re.S)
    if m:
        return json.loads(m.group(1))
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON object in model output")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])  # ignores any trailing prose
    return obj


def extract_files(text: str) -> dict[str, str]:
    """Parse <file path="...">...</file> blocks (whole-file outputs, never diffs)."""
    out = {}
    for m in re.finditer(r'<file path="([^"]+)">\n?(.*?)</file>', text, re.S):
        out[m.group(1).strip()] = m.group(2).rstrip() + "\n"
    return out


def extract_tag(text: str, tag: str) -> str:
    m = re.search(rf"<{tag}>\n?(.*?)</{tag}>", text, re.S)
    return m.group(1).strip() if m else ""
