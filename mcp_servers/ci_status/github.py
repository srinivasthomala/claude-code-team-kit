"""Read-only GitHub Actions and Deployments client used by the ci-status MCP server.

It only reads: it cannot re-run jobs, change code or deploy. Kept separate from the
MCP wiring so it can be tested without a server.
"""

import os
import re
import subprocess
from dataclasses import dataclass

import httpx

API = "https://api.github.com"
ERROR_LINE = re.compile(r"(error|failed|failure|exception|traceback|assert|exit code [1-9])", re.IGNORECASE)
TIMESTAMP = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ")


def _run(cmd: list[str]) -> str:
    try:
        # CLAUDE_PROJECT_DIR is the user's repo when Claude Code starts the server (also from a plugin).
        cwd = os.environ.get("CLAUDE_PROJECT_DIR") or None
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10, cwd=cwd).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def find_token() -> str:
    """GITHUB_TOKEN if set, otherwise the token of a logged-in GitHub CLI."""
    return os.environ.get("GITHUB_TOKEN") or _run(["gh", "auth", "token"])


def find_repo() -> str:
    """owner/name from GITHUB_REPOSITORY, otherwise from the origin remote."""
    if repo := os.environ.get("GITHUB_REPOSITORY"):
        return repo
    url = _run(["git", "remote", "get-url", "origin"])
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(\.git)?$", url)
    if not match:
        raise RuntimeError("Set GITHUB_REPOSITORY=owner/name or run inside a clone with a GitHub origin remote.")
    return match.group(1)


@dataclass
class GitHub:
    repo: str
    client: httpx.Client

    @classmethod
    def from_env(cls) -> "GitHub":
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token := find_token():
            headers["Authorization"] = f"Bearer {token}"
        return cls(find_repo(), httpx.Client(base_url=API, headers=headers, timeout=20, follow_redirects=True))

    def _get(self, path: str, **params) -> httpx.Response:
        response = self.client.get(f"/repos/{self.repo}{path}", params={k: v for k, v in params.items() if v})
        if response.status_code == 404:
            raise RuntimeError(f"Not found: {path} (check the repo name and that the token can read it)")
        response.raise_for_status()
        return response

    def recent_runs(self, branch: str | None = None, limit: int = 10) -> list[dict]:
        runs = self._get("/actions/runs", branch=branch, per_page=min(max(limit, 1), 50)).json()["workflow_runs"]
        return [
            {
                "id": r["id"],
                "workflow": r["name"],
                "branch": r["head_branch"],
                "commit": r["head_sha"][:7],
                "title": r.get("display_title", ""),
                "event": r["event"],
                "status": r["status"],
                "conclusion": r["conclusion"],
                "started": r["run_started_at"],
                "url": r["html_url"],
            }
            for r in runs
        ]

    def failure_details(self, run_id: int, context_lines: int = 40) -> dict:
        jobs = self._get(f"/actions/runs/{run_id}/jobs", per_page=50).json()["jobs"]
        failed = [j for j in jobs if j["conclusion"] in ("failure", "timed_out", "cancelled")]
        details = []
        for job in failed:
            steps = [s["name"] for s in job.get("steps", []) if s["conclusion"] == "failure"]
            log = self._get(f"/actions/jobs/{job['id']}/logs").text
            details.append({"job": job["name"], "failed_steps": steps, "log_excerpt": excerpt(log, context_lines)})
        return {"run_id": run_id, "failed_jobs": details, "jobs_total": len(jobs)}

    def deployments(self, environment: str | None = None, limit: int = 5) -> list[dict]:
        deployments = self._get("/deployments", environment=environment, per_page=min(max(limit, 1), 20)).json()
        result = []
        for d in deployments:
            statuses = self._get(f"/deployments/{d['id']}/statuses", per_page=1).json()
            latest = statuses[0] if statuses else {}
            result.append(
                {
                    "environment": d["environment"],
                    "ref": d["ref"],
                    "commit": d["sha"][:7],
                    "created": d["created_at"],
                    "state": latest.get("state", "unknown"),
                    "url": latest.get("environment_url") or latest.get("target_url") or "",
                }
            )
        return result


def excerpt(log: str, context_lines: int = 40) -> str:
    """The part of a job log around the last error, without timestamps. Keeps answers short."""
    lines = [TIMESTAMP.sub("", line) for line in log.splitlines()]
    error_indexes = [i for i, line in enumerate(lines) if ERROR_LINE.search(line)]
    if not error_indexes:
        return "\n".join(lines[-context_lines:])
    last = error_indexes[-1]
    start = max(0, last - context_lines + 10)
    return "\n".join(lines[start : last + 10])


def health(runs: list[dict]) -> dict:
    finished = [r for r in runs if r["status"] == "completed"]
    passed = sum(r["conclusion"] == "success" for r in finished)
    streak = 0
    for r in finished:
        if r["conclusion"] != "success":
            break
        streak += 1
    return {
        "runs_checked": len(finished),
        "pass_rate_percent": round(100 * passed / len(finished)) if finished else None,
        "latest": finished[0] if finished else None,
        "passing_streak": streak,
        "in_progress": sum(r["status"] != "completed" for r in runs),
    }
