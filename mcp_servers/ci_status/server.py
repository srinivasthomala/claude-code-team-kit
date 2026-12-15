"""ci-status: an MCP server that lets Claude Code answer "why did CI fail?" and "what is on staging?".

Read-only. Uses GITHUB_TOKEN or the GitHub CLI login, and the repo from GITHUB_REPOSITORY
or the git origin remote. Registered for the whole team in .mcp.json.

Run by hand to check it starts:  python mcp_servers/ci_status/server.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # allow running as a script

from mcp.server.mcpserver import MCPServer  # noqa: E402

from mcp_servers.ci_status.github import GitHub, health  # noqa: E402

server = MCPServer(
    "ci-status",
    instructions=(
        "Read-only view of this repo's GitHub Actions runs and deployments. Use ci_health for a quick "
        "overview, recent_runs to find a run, failure_details to see why a run failed, and deployments "
        "to see what is deployed where."
    ),
)
_github: GitHub | None = None


def github() -> GitHub:
    global _github
    if _github is None:
        _github = GitHub.from_env()
    return _github


@server.tool()
def ci_health(branch: str = "main") -> dict:
    """Pass rate, passing streak and latest result of CI on a branch (last 20 runs)."""
    return {"branch": branch, **health(github().recent_runs(branch, 20))}


@server.tool()
def recent_runs(branch: str | None = None, limit: int = 10) -> list[dict]:
    """Recent GitHub Actions runs, newest first, optionally for one branch."""
    return github().recent_runs(branch, limit)


@server.tool()
def failure_details(run_id: int) -> dict:
    """Failed jobs and steps of a run, with the part of each job log around the error."""
    return github().failure_details(run_id)


@server.tool()
def deployments(environment: str | None = None, limit: int = 5) -> list[dict]:
    """Recent deployments (for example to staging or production) and their latest status."""
    return github().deployments(environment, limit)


if __name__ == "__main__":
    server.run()
