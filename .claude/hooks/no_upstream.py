#!/usr/bin/env python3
"""
PreToolUse hook: block any shell command that would write to TheAlgorithms.

Reads the hook JSON on stdin, inspects tool_input.command and exits:
  0 -> allow
  2 -> block (reason on stderr, which Claude Code shows to the model)

Blocked:
  * gh repo fork
  * gh pr/issue write subcommands unless --repo/-R is exactly MY_REPO
  * gh api writes whose arguments mention TheAlgorithms
  * git push to a remote whose push or fetch URL points at TheAlgorithms
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys

MY_REPO = "bdubs784/thealgorithms-python-practice"
# "thealgorithms" not followed by "-python-practice" (my own repo's name).
UPSTREAM_RE = re.compile(r"thealgorithms(?!-python-practice)", re.IGNORECASE)

SEPARATORS = {";", "&", "&&", "|", "||", "\n", "(", ")", "|&", ";;"}
GH_WRITE_VERBS = {
    "create",
    "comment",
    "edit",
    "merge",
    "close",
    "reopen",
    "delete",
    "review",
    "ready",
    "lock",
    "unlock",
    "transfer",
    "pin",
    "unpin",
    "develop",
}
API_WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
API_BODY_FLAGS = {"-f", "-F", "--field", "--raw-field", "--input"}
GIT_ERRORS = (OSError, subprocess.SubprocessError)
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}


class BlockedError(Exception):
    pass


def tokenize(command: str) -> list[str]:
    """Split a shell command into tokens, keeping separators as their own tokens."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        # Unbalanced quotes / heredocs: fall back to a crude split that still
        # exposes "gh"/"git push" tokens, erring on the side of inspecting them.
        return re.findall(r"[;&|()\n]+|[^\s;&|()]+", command)


def split_commands(tokens: list[str]) -> list[list[str]]:
    commands: list[list[str]] = [[]]
    for token in tokens:
        if token in SEPARATORS or set(token) <= set(";&|()\n"):
            commands.append([])
        else:
            commands[-1].append(token)
    return [cmd for cmd in commands if cmd]


def strip_prefix(cmd: list[str]) -> list[str]:
    """Drop leading VAR=value assignments and wrappers like env/sudo/command."""
    i = 0
    while i < len(cmd) and (
        re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", cmd[i])
        or cmd[i] in {"env", "sudo", "command", "exec", "time", "nohup"}
    ):
        i += 1
    return cmd[i:]


def program_name(token: str) -> str:
    name = re.split(r"[\\/]", token)[-1].lower()
    return name.removesuffix(".exe")


def option_value(args: list[str], *names: str) -> str | None:
    for i, arg in enumerate(args):
        for name in names:
            if arg == name and i + 1 < len(args):
                return args[i + 1]
            if name.startswith("--") and arg.startswith(name + "="):
                return arg.split("=", 1)[1]
            if not name.startswith("--") and arg.startswith(name) and arg != name:
                return arg[len(name) :]
    return None


def check_gh(args: list[str], env_repo: str | None) -> None:
    if len(args) < 2:
        return
    group, verb = args[0], args[1]
    if group == "repo" and verb == "fork":
        raise BlockedError("`gh repo fork` is not allowed; work only in " + MY_REPO)

    if group in {"pr", "issue"} and verb in GH_WRITE_VERBS:
        repo = option_value(args, "--repo", "-R") or env_repo
        if repo is None or repo.lower().rstrip("/") != MY_REPO:
            msg = (
                f"`gh {group} {verb}` must pass --repo {MY_REPO} "
                f"(got {repo!r}). Never write to TheAlgorithms."
            )
            raise BlockedError(msg)

    if group == "api":
        method = (option_value(args, "--method", "-X") or "").upper()
        has_body = any(
            a in API_BODY_FLAGS
            or a.startswith(("--field=", "--raw-field=", "--input="))
            for a in args
        )
        is_write = method in API_WRITE_METHODS or (not method and has_body)
        if is_write and any(UPSTREAM_RE.search(a) for a in args[1:]):
            raise BlockedError("`gh api` write targeting TheAlgorithms is not allowed")


def git_output(cwd: str | None, *args: str) -> str:
    try:
        result = subprocess.run(  # noqa: S603
            ["git", *args],  # noqa: S607
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except GIT_ERRORS:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def check_git(args: list[str], cwd: str | None) -> None:
    # Skip git global options (e.g. `git -C dir push`).
    i = 0
    while i < len(args) and args[i].startswith("-"):
        if args[i] == "-C" and i + 1 < len(args):
            cwd = args[i + 1]
        i += 2 if args[i] in GIT_OPTS_WITH_VALUE else 1
    if i >= len(args) or args[i] != "push":
        return
    push_args = args[i + 1 :]

    remote = option_value(push_args, "--repo")
    if remote is None:
        positionals = [a for a in push_args if not a.startswith("-")]
        remote = positionals[0] if positionals else None
    if remote is None:
        branch = git_output(cwd, "rev-parse", "--abbrev-ref", "HEAD")
        remote = (
            git_output(cwd, "config", f"branch.{branch}.pushRemote")
            or git_output(cwd, "config", "remote.pushDefault")
            or git_output(cwd, "config", f"branch.{branch}.remote")
            or "origin"
        )

    targets = [remote]
    if not re.search(r"[:/\\]", remote):  # a remote name, not a URL/path
        targets.append(git_output(cwd, "remote", "get-url", "--push", remote))
        targets.append(git_output(cwd, "remote", "get-url", remote))
    if any(UPSTREAM_RE.search(t) for t in targets if t):
        raise BlockedError(
            f"`git push` to remote {remote!r} points at TheAlgorithms; "
            "push only to origin (" + MY_REPO + ")"
        )


def check_command(command: str, cwd: str | None) -> None:
    for cmd in split_commands(tokenize(command)):
        env_repo = next(
            (t.split("=", 1)[1] for t in cmd if t.startswith("GH_REPO=")), None
        )
        cmd = strip_prefix(cmd)
        if not cmd:
            continue
        name = program_name(cmd[0])
        match name:
            case "gh":
                check_gh(cmd[1:], env_repo)
            case "git":
                check_git(cmd[1:], cwd)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    command = (payload.get("tool_input") or {}).get("command") or ""
    try:
        check_command(command, payload.get("cwd"))
    except BlockedError as reason:
        print(f"BLOCKED by no_upstream hook: {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
