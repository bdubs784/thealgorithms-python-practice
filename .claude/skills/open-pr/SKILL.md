---
name: open-pr
description: Push the current fix/issue-N branch to origin and open a PR in bdubs784/thealgorithms-python-practice (never upstream) with the PR template filled in and "Fixes #N". Use after fix-issue, or when asked to open/create the PR.
argument-hint: "[my-issue-number]"
---

# open-pr

MY_REPO = `bdubs784/thealgorithms-python-practice`. The PR goes **only** there.

## 1. Preconditions

- Current branch matches `fix/issue-<N>-<name>`; take N from it (or `$ARGUMENTS`).
- Working tree clean, commits ahead of `origin/master`.
- `git diff --name-only origin/master...HEAD` touches one algorithm file and not
  `README.md` / `DIRECTORY.md`.
- Checks pass (ruff check, ruff format --check, mypy, doctest) on the changed file.
  If unsure, run the `quality-checker` sub-agent first.
- `gh issue view N --repo bdubs784/thealgorithms-python-practice` exists and is open.

Stop and report if any fail.

## 2. Push to origin only

```bash
git push -u origin HEAD
```

## 3. Write the PR body

Copy `.github/pull_request_template.md` to a temp file and fill it in:

- Above the template: one or two sentences on the bug and the fix, then `Fixes #N`
  (N = issue in MY repo). Reference upstream only in a code span:
  `` `TheAlgorithms/Python#U` `` to avoid cross-reference events upstream.
- Tick `[x]` only items that are actually true (at least one in "Describe your change";
  for a bug fix: "Fix a bug or typo in an existing algorithm?"). Leave untrue items `[ ]`.
- End with: `🤖 Generated with [Claude Code](https://claude.com/claude-code)`

## 4. Create the PR

```bash
gh pr create --repo bdubs784/thealgorithms-python-practice --base master \
  --head <branch> --title "fix(<dir>): <summary>" --body-file <tmp>/pr.md
```

Report the PR URL.
