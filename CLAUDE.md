# CLAUDE.md

Private practice copy of TheAlgorithms/Python for a class assignment.
`origin` = bdubs784/thealgorithms-python-practice, `upstream` = TheAlgorithms/Python (push disabled).
See also @AGENTS.md and @CONTRIBUTING.md.

## Hard rules

- **Never write to TheAlgorithms.** No forks, PRs, issues, comments, pushes or API writes there.
  Reading (`gh issue view N --repo TheAlgorithms/Python`, `git fetch upstream`) is fine.
  Every `gh pr`/`gh issue` write passes `--repo bdubs784/thealgorithms-python-practice`.
  Enforced by `.claude/hooks/no_upstream.py`.
- **One issue per PR**, one algorithm file per PR. A bug fix may add its regression doctest;
  don't otherwise mix code changes with unrelated doctest changes.
- **Branch name:** `fix/issue-N-short-name` (N = issue number in my repo, short-name in kebab-case).
- PR body = filled `.github/pull_request_template.md` with at least one `[x]` and `Fixes #N`.

## CONTRIBUTING.md summary

- Type hints on every parameter and return value.
- Docstring explaining the algorithm, with a Wikipedia (or similar) URL for new algorithms.
- Doctests for **valid and invalid** input; erroneous input raises `ValueError` (or another fitting exception), never prints.
- Return results; no `print()`/`input()` in algorithm code.
- Descriptive snake_case names; lowercase snake_case filenames; no new directories.
- Do **not** edit `README.md` or `DIRECTORY.md` (auto-generated).
- Must pass before PR: `uv run ruff check <files>`, `uv run ruff format --check <files>`,
  `uv run --with mypy mypy --ignore-missing-imports <files>`, `uv run python -m doctest -v <file>`.
  (Upstream CI also runs `ty` informationally.)
- Never fabricate doctest output: run it and paste the real result.
