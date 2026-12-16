# Team instructions for Claude Code

<!-- The TypeScript version of the kit's sample. Claude Code reads this file when it works in
     this folder. Start your own from templates/node/CLAUDE.md. -->

## What this service is

A small invoices library (TypeScript, Node 20+, ES modules). Code in `src/`, tests in `test/`.
Money is always integer cents. Tax rates are basis points (1825 = 18.25%).

## Commands

- Install: `npm ci`
- Test: `npm test`
- Lint and format: `npm run lint && npm run format`
- Type check: `npm run typecheck`
- Everything CI runs: `npm run check`

Run `npm run check` before saying a change is done.

## How we write code

- Never use floating-point division for money. Use integer cents and `divideHalfUp` in `src/pricing.ts`.
- Validate untrusted input with the zod schemas in `src/models.ts`, never by hand.
- Status changes go through `TRANSITIONS` in `src/store.ts`. Paid and void are final.
- No `any`, no `@ts-ignore`, no non-null assertions (`!`) to silence the compiler. Fix the type.
- Imports use the `.js` extension (NodeNext module resolution).
- Every bug fix comes with a test that fails without the fix.

## Never

- Never read, print or edit `.env` files, keys or credentials. Ask a human instead.
- Never commit directly to `main`, force-push, or rewrite published history.
- Never change CI workflows (`.github/workflows/`) unless the task is about CI.
- Never add a dependency without saying why in the pull request description.

## Pull requests

- One topic per pull request. Title in the imperative ("Add late fee to overdue invoices").
- The description says what changed, why, and how it was tested.

## Team agents (in `.claude/agents/`)

- `pr-reviewer`: review a branch or pull request before a human does.
- `test-writer`: write and run tests for changed code.
- `release-helper`: prepare a release: checks, version, notes.
- `ticket-triager`: turn a bug report into a located cause and a fix plan.
