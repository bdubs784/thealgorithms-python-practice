#!/usr/bin/env python3
"""
Feed sample PreToolUse JSON to no_upstream.py and check allow/block decisions.

Run: python .claude/hooks/test_no_upstream.py
Uses a throwaway git repo so remote URLs are deterministic.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HOOK = Path(__file__).with_name("no_upstream.py")
MINE = "--repo bdubs784/thealgorithms-python-practice"

ALLOWED = [
    "gh issue view 123 --repo TheAlgorithms/Python",
    "gh issue list --repo TheAlgorithms/Python --state open",
    "gh pr view 5 -R TheAlgorithms/Python",
    "gh api repos/TheAlgorithms/Python/issues/123",
    f'gh issue create {MINE} --title "Bug" --body "copied from TheAlgorithms #1"',
    f"gh pr create {MINE} --base master --body-file body.md",
    f"gh issue comment 3 {MINE} --body hi",
    "gh pr create --repo=bdubs784/thealgorithms-python-practice --base master",
    "gh api -X POST repos/bdubs784/thealgorithms-python-practice/issues -f title=x",
    "git push -u origin fix/issue-1-foo",
    "git push",
    "git status && git log --oneline -3",
    "ruff check . ; echo 'gh pr create' is just text",
]

BLOCKED = [
    "gh repo fork TheAlgorithms/Python",
    "gh repo fork",
    "gh pr create --base master --title x",
    "gh pr create --repo TheAlgorithms/Python --base master",
    "gh issue comment 123 --repo TheAlgorithms/Python --body hi",
    "gh issue close 123 -R TheAlgorithms/Python",
    "gh pr merge 9",
    "gh pr edit 9 -RTheAlgorithms/Python --title x",
    "GH_REPO=TheAlgorithms/Python gh issue create --title x",
    "gh api -X POST repos/TheAlgorithms/Python/issues/1/comments -f body=x",
    "gh api repos/TheAlgorithms/Python/issues/1/comments -f body=x",
    "gh api --method DELETE repos/TheAlgorithms/Python/issues/comments/1",
    "git push upstream master",
    "git push https://github.com/TheAlgorithms/Python.git HEAD",
    "git -C . push upstream",
    "git status && git push upstream fix/issue-1-foo",
    f"gh issue view 1 {MINE} | gh issue comment 1 --repo TheAlgorithms/Python -b x",
]


def make_repo(root: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(  # noqa: S603
            ["git", *args],  # noqa: S607
            cwd=root,
            check=True,
            capture_output=True,
        )

    git("init", "-q", "-b", "master")
    git(
        "remote",
        "add",
        "origin",
        "https://github.com/bdubs784/thealgorithms-python-practice.git",
    )
    git("remote", "add", "upstream", "https://github.com/TheAlgorithms/Python.git")
    git("remote", "set-url", "--push", "upstream", "DISABLED")


def run_hook(command: str, cwd: str) -> int:
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": cwd,
    }
    result = subprocess.run(  # noqa: S603
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode


def main() -> int:
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        make_repo(Path(tmp))
        for expected, commands in ((0, ALLOWED), (2, BLOCKED)):
            for command in commands:
                code = run_hook(command, tmp)
                ok = code == expected
                failures += not ok
                label = "allow" if expected == 0 else "block"
                print(f"{'PASS' if ok else 'FAIL'} [{label}] exit={code}  {command}")
    print(f"\n{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
