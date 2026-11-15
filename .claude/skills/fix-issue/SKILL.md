---
name: fix-issue
description: Fix an upstream TheAlgorithms/Python issue inside the private practice repo. Takes the upstream issue number, mirrors it as an issue in bdubs784/thealgorithms-python-practice, creates the fix/issue-N branch, reproduces the bug with a failing doctest, fixes it and runs the checks. Use when asked to fix/work on upstream issue N.
argument-hint: <upstream-issue-number>
---

# fix-issue

Upstream issue number: `$ARGUMENTS`. If empty, ask for it and stop.

MY_REPO = `bdubs784/thealgorithms-python-practice`. Never write to TheAlgorithms (read only).

## 1. Read the upstream issue

```bash
gh issue view $ARGUMENTS --repo TheAlgorithms/Python --json number,title,body,state,url,labels
```

Stop and report if it is closed, is a feature request rather than a bug, or touches
more than one algorithm file. Identify the affected file and confirm it exists locally.

## 2. Mirror it in my repo

Write the body to a temp file, then create the issue. Put the upstream reference in a
code span (`` `TheAlgorithms/Python#N` ``) so GitHub does not create a cross-reference
event on the upstream issue.

```bash
gh issue create --repo bdubs784/thealgorithms-python-practice \
  --title "<upstream title>" --body-file <tmp>/issue.md
```

Body: `Mirrored from upstream issue \`TheAlgorithms/Python#N\`` + the original body.
Record the new issue number **M** from the returned URL.

## 3. Branch

```bash
git switch master && git pull --ff-only origin master
git switch -c fix/issue-M-<short-kebab-name>
```

## 4. Reproduce with a failing doctest

Add a doctest to the affected function that states the **correct** expected behavior
(valid result, or `Traceback ... ValueError: ...` for invalid input). Run it and confirm
it fails for the reason in the issue:

```bash
uv run python -m doctest -v <file>
```

Show the real failing output. Never invent output.

## 5. Fix

Minimal change in that one file. Follow CLAUDE.md / CONTRIBUTING.md: type hints,
`ValueError` on bad input, doctests for valid and invalid input, no prints, no
README.md/DIRECTORY.md edits.

## 6. Checks

Run on the changed file(s) and paste results; fix and rerun until all pass:

```bash
uv run ruff check <file>
uv run ruff format --check <file>
uv run --with mypy mypy --ignore-missing-imports <file>
uv run python -m doctest -v <file>
```

Optionally delegate to the `quality-checker` and `contributing-reviewer` sub-agents.

## 7. Commit

```bash
git add <file>
git commit -m "fix(<dir>): <summary>" -m "Fixes #M"
```

Report: upstream issue, my issue M, branch, before/after doctest result. Next step: `/open-pr`.
