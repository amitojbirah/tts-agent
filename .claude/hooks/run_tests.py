"""PostToolUse hook: run pytest after Claude edits a .py file.

Exit 0 = fine (or not a .py file, or no tests collected).
Exit 2 = tests failed; pytest's output goes to stderr so Claude sees it.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

NO_TESTS_COLLECTED = 5


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    file_path = (payload.get("tool_input") or {}).get("file_path") or ""
    if not file_path.endswith(".py"):
        return 0

    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or str(Path(__file__).resolve().parents[2])
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=project_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode in (0, NO_TESTS_COLLECTED):
        return 0
    sys.stderr.write(result.stdout + result.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
