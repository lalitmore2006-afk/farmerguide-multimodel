"""
AgriMind AI - Claude Code quality-gate hook.

Usage (configured in .claude/settings.json):
  python quality_gate.py pre    PreToolUse  (Edit|Write|MultiEdit): block edits to secrets, model artifacts and the DB.
  python quality_gate.py post   PostToolUse (Edit|Write|MultiEdit): syntax-check edited backend Python files.

Reads the hook JSON payload from stdin. Exit 0 lets the call proceed. Exit 2 blocks it
(pre) or reports the problem back to Claude (post), with the reason on stderr.
Standard library only.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

PROTECTED_SUFFIXES = {".pkl", ".pth", ".bin", ".safetensors", ".db"}


def _load_payload() -> dict:
    try:
        return json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return {}


def _file_path(payload: dict) -> str:
    return (payload.get("tool_input") or {}).get("file_path") or ""


def _is_protected(path: str) -> str | None:
    p = Path(path)
    name = p.name.lower()
    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return "secrets file (.env)"
    if p.suffix.lower() in PROTECTED_SUFFIXES:
        return f"binary artifact ({p.suffix.lower()}: model weights or database)"
    return None


def pre(payload: dict) -> int:
    path = _file_path(payload)
    reason = _is_protected(path) if path else None
    if reason:
        print(
            f"Blocked by project hook: '{path}' is a protected {reason}. "
            "Editing it requires explicit user approval. Ask the user, who can make the change manually.",
            file=sys.stderr,
        )
        return 2
    return 0


def _backend_python(project_dir: Path) -> str:
    venv_py = project_dir / "backend" / ".venv" / "Scripts" / "python.exe"
    if not venv_py.exists():
        venv_py = project_dir / "backend" / ".venv" / "bin" / "python"
    return str(venv_py) if venv_py.exists() else sys.executable


def post(payload: dict) -> int:
    path = _file_path(payload)
    if not path.lower().endswith(".py"):
        return 0
    project_dir = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or ".").resolve()
    target = Path(path).resolve()
    try:
        target.relative_to(project_dir / "backend")
    except ValueError:
        return 0  # only backend Python is checked
    if not target.exists():
        return 0
    result = subprocess.run(
        [_backend_python(project_dir), "-m", "py_compile", str(target)],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        print(
            f"Syntax check failed for {target} (backend venv interpreter):\n"
            f"{(result.stderr or result.stdout).strip()}",
            file=sys.stderr,
        )
        return 2
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    payload = _load_payload()
    if mode == "pre":
        return pre(payload)
    if mode == "post":
        return post(payload)
    print(f"quality_gate.py: unknown mode '{mode}'", file=sys.stderr)
    return 0  # never block on misconfiguration


if __name__ == "__main__":
    sys.exit(main())
