# Team instructions for Claude Code

<!-- Fill in every section for your repo, then delete these comments. Keep it short:
     Claude reads this file at the start of every session. Rules that must never be
     broken also belong in .claude/hooks/guard.py, because hooks are enforced and
     instructions are only followed. See examples/node-invoices/CLAUDE.md in the kit repo for a filled-in example. -->

## What this service is

<!-- One or two lines: what it does, language and framework, where code and tests live. -->

## Commands

- Install: `npm ci`
- Test: `npm test`
- Lint and format: `npm run lint && npm run format`
- Type check: `npm run typecheck`
- Run locally: `npm run dev`

<!-- Use your package manager (pnpm, yarn, bun) and your real script names. -->

Run the tests, the type check and the linter before saying a change is done.

## How we write code

<!-- The rules a new teammate gets wrong in their first month. Be specific:
     "Use the db.session context manager, never open connections by hand" beats "write clean code". -->

- No `any`, no `@ts-ignore`, no non-null assertions (`!`) to silence the compiler. Fix the type.
- Validate untrusted input with schemas (zod or your validator), never by hand.
- Every bug fix comes with a test that fails without the fix.
- Follow the existing style; do not reformat unrelated code.

## Never

- Never read, print or edit `.env` files, keys or credentials. Ask a human instead.
- Never commit directly to `main`, force-push, or rewrite published history.
- Never change CI workflows (`.github/workflows/`) unless the task is about CI.
- Never add a dependency without saying why in the pull request description.

## Pull requests

- One topic per pull request, title in the imperative.
- The description says what changed, why, and how it was tested.

## Team agents (in `.claude/agents/`)

- `pr-reviewer`: review a branch or pull request before a human does.
- `test-writer`: write and run tests for changed code.
- `release-helper`: prepare a release: checks, version, notes.
- `ticket-triager`: turn a bug report into a located cause and a fix plan.
