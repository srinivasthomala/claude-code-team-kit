---
name: setup
description: Set up this repository for the team-kit plugin. Adds team rules (CLAUDE.md), permission rules, the AI pull request review workflow and Slack alerts for CI failures, and turns the plugin on for everyone who clones the repo. Use when the user runs /team-kit:setup or asks to set up the team kit in a repo.
disable-model-invocation: true
---

# Set up the team kit in this repository

The plugin already gives this session the agents, the guardrail hooks, format-on-edit and the
ci-status MCP server. This skill adds the parts a plugin cannot carry, because they live in
the repository. Templates are in `${CLAUDE_PLUGIN_ROOT}/templates/`.

Rules for every step:
- Never overwrite an existing file. If the target exists and differs, write the kit's version
  next to it as `<name>.kit<ext>` (for example `CLAUDE.kit.md`) and tell the user to merge it.
- Ask before each step that writes files, with one line on what it adds. The user may skip any.
- Do not touch `.env` files or secrets. The user adds secrets in GitHub themselves.

## 1. Detect the stack

Look at the repository root. `package.json` means **node**. `pyproject.toml`, `requirements.txt`
or `setup.py` means **python**. If both or neither, ask the user. Call the answer STACK.

## 2. Team rules: CLAUDE.md

Copy `${CLAUDE_PLUGIN_ROOT}/templates/STACK/CLAUDE.md` to `CLAUDE.md`. Then fill in what you can
from the repo itself: the real install, test, lint and run commands (from `package.json`
scripts, `pyproject.toml`, `Makefile` or the CI workflow) and one line on what the service is.
Leave the "How we write code" section for the team, with its comment in place.

## 3. Keep secrets out of git

Make sure `.gitignore` (create it if missing) ignores secret files. Add each of these lines that
is not already covered, under a `# Secrets (added by team-kit)` comment. If you add any line, end
the block with `!.env.example` even if the file already has it higher up: in `.gitignore` the
last matching line wins, so the exception must come after `.env.*`.

```gitignore
.env
.env.*
!.env.example
*.pem
*.key
```

Then run `git ls-files` and look for files those patterns match that are already committed. Do
not open them, delete them or untrack them yourself. If there are any, tell the user plainly:
the file is still in git history, so run `git rm --cached <file>`, commit, and change (rotate)
every secret it contained, because anyone with access to the repo may have seen them.

## 4. Permissions

Plugins cannot ship permission rules. Merge `${CLAUDE_PLUGIN_ROOT}/templates/STACK/permissions.json`
into `.claude/settings.json`: add each `allow` and `deny` entry that is missing, keep everything
already there, and never remove a rule. Adjust the `allow` commands to the scripts this repo
really has.

## 5. Turn the plugin on for the whole team

In the same `.claude/settings.json`, add (merging with what is there):

```json
{
  "extraKnownMarketplaces": {
    "claude-code-team-kit": {
      "source": { "source": "github", "repo": "srinivasthomala/claude-code-team-kit" }
    }
  },
  "enabledPlugins": { "team-kit@claude-code-team-kit": true }
}
```

Teammates who open the repo in Claude Code are then offered the plugin.

## 6. AI review on every pull request

Copy `${CLAUDE_PLUGIN_ROOT}/templates/github/claude-review.yml` to
`.github/workflows/claude-review.yml`, and `${CLAUDE_PLUGIN_ROOT}/agents/pr-reviewer.md` to
`.claude/agents/pr-reviewer.md` (the workflow reads the checklist from there). Tell the user to
add the `ANTHROPIC_API_KEY` repository secret in GitHub (Settings > Secrets and variables >
Actions). Never ask them to paste the key into the chat.

## 7. Slack alert when CI fails

Copy `${CLAUDE_PLUGIN_ROOT}/templates/github/ci-failure-slack.yml` to
`.github/workflows/ci-failure-slack.yml` and `${CLAUDE_PLUGIN_ROOT}/templates/github/ci_failure_slack.py`
to `.github/scripts/ci_failure_slack.py`. Find the `name:` of the repo's main CI workflow and put
it in the `workflows:` list (the template says `CI`). If the repo has no CI workflow, offer
`${CLAUDE_PLUGIN_ROOT}/templates/STACK/ci.yml` as `.github/workflows/ci.yml`. Tell the user to
create a Slack incoming webhook and save it as the `SLACK_WEBHOOK_URL` repository secret.

## 8. Finish

List what was added, what was written as `.kit` files to merge, and the secrets to add. Remind
the user the hooks need `python3` (3.11+) on the PATH. The ci-status MCP server installs its own
packages the first time it starts (about 30 seconds, once per computer). The format hook uses
ruff (Python) or the repo's ESLint and Prettier (Node) when installed. Writes to
`.github/workflows/` and `.claude/settings.json` ask for approval: that is the kit's guardrail. Suggest committing on a branch and opening a pull request, so the new review
workflow reviews its own setup.
