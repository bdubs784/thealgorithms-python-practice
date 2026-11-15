# Agent Workflow

How Claude Code is set up in this private practice copy of TheAlgorithms/Python, and
why each piece exists. The assignment: fix a real upstream issue following
`CONTRIBUTING.md`, but open the issue and PR **only** in
`bdubs784/thealgorithms-python-practice`, never in TheAlgorithms/Python.

| Feature | File(s) | Kind |
| --- | --- | --- |
| Project rules | `CLAUDE.md` | Memory (always loaded) |
| Upstream guard | `.claude/hooks/no_upstream.py`, `.claude/settings.json` | PreToolUse hook |
| Hook tests | `.claude/hooks/test_no_upstream.py` | Script |
| Fix an issue | `.claude/skills/fix-issue/SKILL.md` | Skill (`/fix-issue N`) |
| Open the PR | `.claude/skills/open-pr/SKILL.md` | Skill (`/open-pr`) |
| Quality checks | `.claude/agents/quality-checker.md` | Sub-agent |
| Rules review | `.claude/agents/contributing-reviewer.md` | Sub-agent |

## End-to-end flow

1. `/fix-issue <upstream N>`: read the upstream issue, mirror it as issue M in my repo,
   create `fix/issue-M-short-name`, add a failing doctest, fix, run the checks, commit.
2. Run the `quality-checker` and `contributing-reviewer` sub-agents and fix anything they flag.
3. `/open-pr`: push to `origin`, open the PR in my repo with the template filled in and `Fixes #M`.

The hook runs underneath all of this and blocks anything that would write upstream.

## CLAUDE.md: always-true rules

**What:** a short list of rules that hold for every task: never write to
TheAlgorithms, a summary of CONTRIBUTING.md (type hints, doctests for valid and invalid
input, `ValueError` on bad input, no `README.md`/`DIRECTORY.md` edits, ruff/mypy/doctest
must pass), branch naming `fix/issue-N-short-name`, and one issue per PR.

**Why:** Claude loads CLAUDE.md into every session, so these rules don't have to be
repeated in prompts. It's kept short on purpose: the longer it gets, the more likely a
rule gets ignored. Step-by-step procedures go in skills instead.

## PreToolUse hook: `no_upstream.py`

**What:** before every Bash/PowerShell tool call, Claude Code sends the command to
this script as JSON on stdin. The script tokenizes it (respecting quotes and splitting on
`;`, `&&`, `||`, `|` and newlines) and exits **2** with a reason on stderr when it finds:

- `gh repo fork`
- `gh pr|issue <create|comment|edit|merge|close|reopen|delete|review|...>` whose
  `--repo`/`-R`/`GH_REPO` isn't exactly `bdubs784/thealgorithms-python-practice`
  (leaving out `--repo` also blocks it, because then gh would guess the repo)
- `gh api` writes (`-X POST/PUT/PATCH/DELETE`, or `-f/-F/--input`, which imply POST)
  whose arguments mention TheAlgorithms
- `git push` to a remote (by name, URL, `--repo`, or the default push remote) whose
  push **or** fetch URL points at TheAlgorithms

Read commands such as `gh issue view N --repo TheAlgorithms/Python` and `git fetch upstream`
are allowed.

Matching uses the pattern `thealgorithms(?!-python-practice)`, because my own repo's
name also contains "thealgorithms". A plain substring check would block pushes to `origin`.
Fetch URLs are checked too: `upstream`'s push URL is `DISABLED` today, but if someone
re-enables it, it would point at TheAlgorithms again.

**Why:** CLAUDE.md only tells the model what to do, and the model can still slip.
A hook runs every time, whatever the model decides, so the worst mistake for this
assignment (posting to a real open-source project) can't happen by accident. Exit code 2
also sends the reason back to Claude so it can correct itself.

**Test:** `python .claude/hooks/test_no_upstream.py` feeds sample PreToolUse JSON for
13 allowed and 17 blocked commands against a throwaway git repo with the same remote
layout, and prints PASS/FAIL for each.

## Skill: `fix-issue`

**What:** `/fix-issue <upstream N>` reads the upstream issue (read-only), mirrors it
into my repo, creates the branch, reproduces the bug with a failing doctest, applies a
minimal fix and runs ruff, ruff format, mypy and doctest.

**Why:** the procedure is long and the order matters. Writing the failing doctest
before the fix shows the bug is real and that the fix is what makes it pass. A skill
loads only when it's used, so CLAUDE.md stays short. The upstream reference is written
in a code span so GitHub doesn't add a cross-reference event to the upstream issue.

## Skill: `open-pr`

**What:** checks preconditions (branch name, one file, checks passing, issue exists),
runs `git push -u origin HEAD`, fills in `.github/pull_request_template.md` (at least
one `[x]` in "Describe your change", ticks only what's true, adds `Fixes #M`) and runs
`gh pr create --repo bdubs784/thealgorithms-python-practice --base master`.

**Why:** upstream's `algorithms-keeper` bot closes PRs that have no ticked box, and
`Fixes #M` auto-closes my mirrored issue when the PR merges. Passing `--repo` explicitly
every time also keeps the PR from going to the wrong repo, and the hook enforces it.

## Sub-agent: `quality-checker`

**What:** runs ruff check, ruff format --check, mypy and doctests on the files changed
versus `origin/master` and reports PASS/FAIL with the real output. Its tools are limited
to Bash/Read/Grep/Glob, and its instructions forbid fixing or formatting anything.

**Why:** these are the checks CI runs. Running them in a separate context keeps long
tool output out of the main conversation. Because the agent only reports, I get an
honest result instead of one where the checker quietly fixed the problem.

## Sub-agent: `contributing-reviewer`

**What:** a read-only review of the diff against every CONTRIBUTING.md rule, the
CLAUDE.md repo rules and each item of the PR template checklist. It gives a PASS/FAIL
with evidence for each rule and a READY / NOT READY verdict.

**Why:** a reviewer with a fresh context hasn't seen the reasoning behind the fix, so
it's less likely to go easy on the code. It also checks the rules no tool can enforce
(naming, docstrings, URLs, doctests for invalid input, whether a box can honestly be ticked).
