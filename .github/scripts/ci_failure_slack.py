#!/usr/bin/env python3
"""Post a Slack message when a CI run fails: which job and step broke, who pushed, the last
lines of the failing log, and a button to open the run.

Run by .github/workflows/ci-failure-slack.yml. Needs:
    SLACK_WEBHOOK_URL   a Slack incoming webhook (repo secret). If unset, prints and exits 0.
    GH_TOKEN            for the GitHub CLI (the workflow passes GITHUB_TOKEN).
    GITHUB_REPOSITORY   owner/repo (set by GitHub Actions).

    python .github/scripts/ci_failure_slack.py <run_id>

Standard library only, plus the `gh` CLI that GitHub-hosted runners already have.
"""

import json
import os
import re
import subprocess
import sys
import urllib.request

LOG_LINES = 25
LOG_CHARS = 2500
ERROR_WORDS = re.compile(r"error|fail|exception|traceback|assert", re.IGNORECASE)
PREFIX = re.compile(r"^[^\t]*\t[^\t]*\t\d{4}-\d\d-\d\dT[\d:.]+Z ?")  # gh --log-failed: job, step, time
ANSI = re.compile(r"\x1b\[[0-9;]*m|\^\[\[[0-9;]*m")
NOISE = re.compile(r"^(##\[(group|endgroup)\]|shell: |env:$|  [A-Z_]+: )")


def gh(*args: str) -> str:
    return subprocess.run(
        ["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True
    ).stdout


def run_info(run_id: str, repo: str) -> dict:
    fields = "displayTitle,headBranch,headSha,url,event,workflowName,conclusion,jobs"
    return json.loads(gh("run", "view", run_id, "-R", repo, "--json", fields))


def failed_log(run_id: str, repo: str) -> str:
    try:
        return gh("run", "view", run_id, "-R", repo, "--log-failed")
    except subprocess.CalledProcessError:
        return ""


def commit_author(sha: str, repo: str) -> str:
    try:
        return gh("api", f"repos/{repo}/commits/{sha}", "--jq", ".author.login // .commit.author.name").strip()
    except subprocess.CalledProcessError:
        return "unknown"


def failures(info: dict) -> list[str]:
    """'job › step' for every failed step, or just the job if no step is marked failed."""
    out = []
    for job in info.get("jobs", []):
        if job.get("conclusion") not in ("failure", "timed_out"):
            continue
        steps = [s["name"] for s in job.get("steps", []) if s.get("conclusion") == "failure"]
        out.extend(f"{job['name']} › {s}" for s in steps) if steps else out.append(job["name"])
    return out


def excerpt(log: str) -> str:
    """The lines leading up to the first error GitHub marked, else the last error-looking line.

    gh's job/step/time prefixes, color codes and setup noise are removed.
    """
    lines = [ANSI.sub("", PREFIX.sub("", line)).rstrip() for line in log.splitlines()]
    lines = [line for line in lines if line.strip() and not NOISE.match(line)]
    if not lines:
        return ""
    marked = [i for i, line in enumerate(lines) if line.startswith("##[error]")]
    errors = [i for i, line in enumerate(lines) if ERROR_WORDS.search(line)]
    anchor = marked[0] if marked else (errors[-1] if errors else len(lines) - 1)
    end = anchor + 1
    text = "\n".join(line.replace("##[error]", "") for line in lines[max(0, end - LOG_LINES) : end])
    return text[-LOG_CHARS:]


def build_message(info: dict, repo: str, author: str, log_excerpt: str) -> dict:
    branch, sha = info["headBranch"], info["headSha"][:7]
    failed = failures(info) or ["(no failed job reported)"]
    title = f"CI failed on {branch}: {info['displayTitle']}"
    blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": f"🔴 {info['workflowName']} failed", "emoji": True}},
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Repo*\n<https://github.com/{repo}|{repo}>"},
                {"type": "mrkdwn", "text": f"*Branch*\n`{branch}`"},
                {
                    "type": "mrkdwn",
                    "text": f"*Commit*\n<https://github.com/{repo}/commit/{info['headSha']}|{sha}> by {author}",
                },
                {"type": "mrkdwn", "text": f"*Trigger*\n{info['event']}"},
            ],
        },
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": f"*{info['displayTitle']}*\n" + "\n".join(f"• {f}" for f in failed)},
        },
    ]
    if log_excerpt:
        safe = log_excerpt.replace("```", "'''")
        blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": f"```{safe}```"}})
    blocks.append(
        {
            "type": "actions",
            "elements": [
                {"type": "button", "text": {"type": "plain_text", "text": "Open the run"}, "url": info["url"]}
            ],
        }
    )
    return {"text": title, "blocks": blocks}


def post(webhook: str, message: dict) -> None:
    request = urllib.request.Request(
        webhook, data=json.dumps(message).encode(), headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f"Slack returned {response.status}")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    run_id, repo = sys.argv[1], os.environ["GITHUB_REPOSITORY"]
    info = run_info(run_id, repo)
    if info.get("conclusion") not in ("failure", "timed_out"):
        print(f"Run {run_id} concluded {info.get('conclusion')!r}; nothing to report.")
        return 0
    message = build_message(info, repo, commit_author(info["headSha"], repo), excerpt(failed_log(run_id, repo)))
    webhook = os.environ.get("SLACK_WEBHOOK_URL", "")
    if not webhook:
        print("SLACK_WEBHOOK_URL is not set; this is the message that would be sent:")
        print(json.dumps(message, indent=2, ensure_ascii=False))
        return 0
    post(webhook, message)
    print(f"Sent Slack alert for run {run_id}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
