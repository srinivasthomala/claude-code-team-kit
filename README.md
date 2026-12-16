# Claude Code team kit

A ready-to-use Claude Code setup for software teams: shared team rules, four specialist
agents, guardrails that are enforced in code, AI review on every pull request, and a
custom MCP server that tells Claude why CI failed and what is deployed where.

Copy it into your repo with one command, fill in one file, and every engineer on the team
gets the same Claude: same rules, same agents, same safety limits.

![CI](https://github.com/srinivasthomala/claude-code-team-kit/actions/workflows/ci.yml/badge.svg)

## See it in action

[Pull request #1](https://github.com/srinivasthomala/claude-code-team-kit/pull/1) adds a coupon
feature with two planted bugs. Its own test passes and CI is green, so only the AI review can
catch them. It did, in about 40 seconds, with the failing input and a fix for each:

![AI review comments on the demo pull request](docs/ai-review-demo.png)

Start a new repo from this kit with the **Use this template** button at the top of the page,
or add it to an existing repo with the installer below.

## What's inside

| Part | File | What it does |
|---|---|---|
| Team rules | `CLAUDE.md` | Commands, coding rules and a "never do" list that Claude reads at the start of every session. `templates/python/` and `templates/node/` have starting versions for your repo. |
| PR reviewer | `.claude/agents/pr-reviewer.md` | Reviews a branch or pull request for bugs, security problems and broken team rules. Confirms each finding before reporting it. Never edits code. |
| Test writer | `.claude/agents/test-writer.md` | Writes tests for changed code, runs them, and checks that a bug-fix test fails without the fix. Only touches test files. |
| Release helper | `.claude/agents/release-helper.md` | Runs every check, picks the next version from the changes, writes release notes. Asks before any push, tag or deploy. |
| Ticket triager | `.claude/agents/ticket-triager.md` | Turns a bug report or stack trace into a reproduced cause, a severity and a fix plan. |
| Guardrails | `.claude/hooks/guard.py` | Runs before every tool call. Blocks reading or editing secrets (`.env`, keys), force-push, pushing to main, `rm -rf` of whole folders, `curl \| sh`, destructive SQL. Asks a human before `git reset --hard`, publishing packages or `terraform apply`. |
| Auto-format | `.claude/hooks/format_after_edit.py` | Formats each file right after Claude edits it (ruff for Python, ESLint and Prettier for JS/TS) and sends remaining lint errors back to Claude to fix. |
| AI pull request review | `.github/workflows/claude-review.yml` | On every pull request, Claude reviews the change with the same checklist as the PR reviewer and leaves inline comments. |
| CI status MCP server | `mcp_servers/ci_status/` | Read-only tools for GitHub Actions and Deployments: `ci_health`, `recent_runs`, `failure_details` (the log lines around the error), `deployments`. Registered for the whole team in `.mcp.json`. |
| Slack alert when CI fails | `.github/workflows/ci-failure-slack.yml` | When CI fails on main, posts to Slack: which job and step broke, who pushed, the log lines up to the error, and a button to the run. |
| Claude Code plugin | `plugin/` | All of the above as one installable plugin, plus `/team-kit:setup` to add the repo files. |

The repo also contains a small invoices API in Python (`app/`, `tests/`) and the same service
in TypeScript (`examples/node-invoices/`, with its own `CLAUDE.md`), so you can see every part
working on real code before you install it in yours.

## Why hooks and not only instructions

`CLAUDE.md` is guidance: Claude follows it almost always. Hooks are enforcement: a blocked
command never runs, whatever the prompt says. Put the rules that must never be broken
(secrets, force-push, production changes) in `guard.py`, and everything else in `CLAUDE.md`.

## Install as a plugin (fastest)

In Claude Code, inside your repo:

```text
/plugin install team-kit --marketplace srinivasthomala/claude-code-team-kit
/team-kit:setup
```

The plugin brings the four agents (as `team-kit:pr-reviewer` and so on), the guardrail and
format hooks, and the `ci-status` MCP server, which installs its own Python packages the first
time it starts (about 30 seconds, once per computer). `/team-kit:setup` then adds what has to
live in the repo: `CLAUDE.md` filled in from your project, permission rules, the AI review and
Slack alert workflows, and a setting that offers the plugin to every teammate who opens the
repo. It asks before each step and never overwrites your files.

Needs `python3` (3.11+) on the PATH for the hooks. Older Claude Code: run
`/plugin marketplace add srinivasthomala/claude-code-team-kit`, then `/plugin install team-kit@claude-code-team-kit`.

## Or copy the files into your repo

Prefer plain files you can edit and review in one pull request:

```bash
git clone https://github.com/srinivasthomala/claude-code-team-kit
python claude-code-team-kit/scripts/install.py /path/to/your-repo                        # dry run: shows what it would copy
python claude-code-team-kit/scripts/install.py /path/to/your-repo --apply                # Python repo
python claude-code-team-kit/scripts/install.py /path/to/your-repo --stack node --apply   # Node/TypeScript repo
```

It never overwrites your files. Where a file already exists, the kit's version is saved next
to it as `name.kit.ext` for you to merge.

Then:

1. **Fill in `CLAUDE.md`** with your commands, rules and never-do list. This is the part that
   makes the kit yours; budget an hour with the team.
2. **Install the tools** the hooks and the MCP server use: `pip install "mcp>=2.3,<3" ruff`
   (for Node repos, ruff is not needed; the format hook uses your ESLint and Prettier).
3. **Turn on AI review:** in GitHub, Settings → Secrets and variables → Actions → add
   `ANTHROPIC_API_KEY`. For Slack alerts, add `SLACK_WEBHOOK_URL` (a Slack incoming webhook)
   and set `workflows:` in `ci-failure-slack.yml` to your CI workflow's name.
4. **Open Claude Code** in the repo and accept the trust prompt. Run `/agents` to see the four
   agents and `/hooks` to see the guardrails. Claude asks once before starting the `ci-status`
   server from `.mcp.json`.
5. **Commit it**, so the whole team gets the same setup on their next pull.

The hooks call `python3`. On Windows, make sure `python3` runs in Git Bash (the Python
installer or the Microsoft Store version both provide it).

## Using it

```text
> Use the pr-reviewer agent on my branch
> Use the test-writer agent for the late-fee change
> A customer says invoice 1042 shows the wrong total. Use the ticket-triager agent.
> Why did CI fail on main?            (uses the ci-status MCP server)
> What's deployed on staging?
> Use the release-helper agent to prepare a release
```

## Try it on the sample app

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q        # the app, the hooks, the MCP server, the Slack alert, the plugin and the installer

cd examples/node-invoices && npm ci && npm run check   # the TypeScript version
```

## Customize

- **Different stack:** change the commands in `CLAUDE.md`. The agents read them from there.
  Add your formatter to `format_after_edit.py`. Go, Java and others work the same way.
- **Changed a kit file?** Run `python scripts/build_plugin.py` to update `plugin/`. A test fails
  if you forget.
- **Stricter or looser guardrails:** edit the lists at the top of `guard.py`, then add a test
  case to `tests/test_hooks.py`.
- **More agents:** add a Markdown file to `.claude/agents/`. Give it a clear `description`
  (Claude uses it to decide when to delegate) and only the tools it needs.
- **Your own systems:** `mcp_servers/ci_status/` is a small template for a read-only MCP
  server. The same pattern works for your ticket tracker, feature flags or metrics.

## About

Built by Srinivas Thomala. I was a Senior Software Engineer at Bloomberg (2021 to 2026), where
I built Claude Code sub-agents for build and deploy chores, unit-test generation and automated
code review, and used MCP servers for ticket debugging and monitoring. This kit is the
generic, open version of that setup.

MIT licensed. Issues and pull requests welcome.
