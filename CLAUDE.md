# Team instructions for Claude Code

<!-- Copy this file to the root of your repo and replace each section with your team's facts.
     Keep it short: Claude reads it at the start of every session. Rules that must never be
     broken belong in hooks (.claude/hooks), not only here. -->

## What this service is

A small invoices API (FastAPI, Python 3.11+). Code in `app/`, tests in `tests/`.
Money is always integer cents. Tax rates are basis points (1825 = 18.25%).

## Commands

- Install: `pip install -r requirements.txt`
- Test: `python -m pytest -q`
- Lint and format: `ruff check . && ruff format .`
- Run locally: `uvicorn app.main:app --reload`

Run the tests and the linter before saying a change is done.

## How we write code

- Never use floats for money. Use integer cents and `Decimal` for rounding (ROUND_HALF_UP).
- Validate input with Pydantic models in `app/models.py`, not by hand in route handlers.
- Invoice status changes go through `TRANSITIONS` in `app/store.py`. Paid and void are final.
- Every bug fix comes with a test that fails without the fix.
- Keep functions small and typed. Follow the existing style; do not reformat unrelated code.

## Never

- Never read, print or edit `.env` files, keys or credentials. Ask a human instead.
- Never commit directly to `main`, force-push, or rewrite published history.
- Never change CI workflows (`.github/workflows/`) unless the task is about CI.
- Never add a dependency without saying why in the pull request description.

## Pull requests

- One topic per pull request. Title in the imperative ("Add late fee to overdue invoices").
- The description says what changed, why, and how it was tested.
- The `pr-reviewer` agent and the Claude review workflow check every pull request against this file.

## Team agents (in `.claude/agents/`)

- `pr-reviewer`: review a branch or pull request before a human does.
- `test-writer`: write and run tests for changed code.
- `release-helper`: prepare a release: checks, version, notes.
- `ticket-triager`: turn a bug report into a located cause and a fix plan.
