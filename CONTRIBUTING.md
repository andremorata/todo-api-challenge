# Contributing

This repository follows a simple fork → branch → PR flow.

## Setup

See [README.md](README.md) for environment requirements (Docker is the easiest
path; a local Python 3.11+ venv works too).

Before pushing, please run the test suite:

```bash
pytest
```

## Branching

Create a branch off `main` per change. The recommended name format is:

```
<type>/<short-description>
```

Where `<type>` is one of:

- `fix/` — bug fix
- `feat/` — new behaviour
- `refactor/` — internal change with no behavioural impact
- `docs/` — documentation only

Examples:

- `fix/delete-returns-404-when-missing`
- `feat/add-search-by-tag`
- `refactor/extract-attachment-store`

If the change targets a tracked issue from [ISSUES.md](ISSUES.md), include the
issue number in the branch name (e.g. `fix/issue-1-delete-404`).

## Commit messages

Commits should be in the imperative mood and explain the *why* when not
obvious. Conventional-Commits-style prefixes (`feat:`, `fix:`, `refactor:`,
`chore:`, `docs:`, `test:`) are used throughout the existing history.

A good commit message:

```
fix: return 404 from DELETE /tasks/{id} when task does not exist

Previously the delete route called repo.delete() without checking
existence, which silently succeeded against a non-existent id. The
documented behaviour (API.md) is 404 in that case. The service now
verifies the task before deleting.
```

## Pull requests

Open a PR against `main`. The PR description should cover:

- **What** changed.
- **Why** — the bug or use case it addresses (link to the relevant entry in
  ISSUES.md when applicable).
- **How** — a brief overview of the approach. For non-trivial logic, mention
  the alternatives considered and why they were rejected.
- **Tests** — what was added or modified, and any cases intentionally left
  out.
- **Risks / follow-ups** — anything reviewers should pay attention to.

### PR checklist

Tick each item in your PR body:

- [ ] All existing tests still pass (`pytest`).
- [ ] New behaviour is covered by tests, or a deliberate decision not to test
      something is explained.
- [ ] Documentation (`README.md`, `API.md`, `ARCHITECTURE.md`) is updated when
      the change is user-visible.
- [ ] No new warnings introduced in the test run.
- [ ] No credentials, local database files or other generated artefacts are
      committed.

## Code style

- Follow the existing layered structure (route → service → repository).
- Keep services free of HTTP concerns; keep repositories free of business
  rules.
- Prefer the deep modules (`TaskService`, `AttachmentStore`, `StatsService`)
  over scattering logic across routes.
- Run `python -m compileall app` to catch syntax errors before pushing if you
  don't have a linter wired up locally.
