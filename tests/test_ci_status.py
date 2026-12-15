"""Tests for the ci-status MCP server, with GitHub's API replaced by canned responses."""

import asyncio

import httpx
import pytest

from mcp_servers.ci_status import server as ci_server
from mcp_servers.ci_status.github import GitHub, excerpt, health

RUNS = {
    "workflow_runs": [
        {
            "id": 3,
            "name": "CI",
            "head_branch": "main",
            "head_sha": "c" * 40,
            "display_title": "Add late fees",
            "event": "push",
            "status": "completed",
            "conclusion": "failure",
            "run_started_at": "2026-12-15T10:00:00Z",
            "html_url": "https://github.com/o/r/actions/runs/3",
        },
        {
            "id": 2,
            "name": "CI",
            "head_branch": "main",
            "head_sha": "b" * 40,
            "display_title": "Fix rounding",
            "event": "push",
            "status": "completed",
            "conclusion": "success",
            "run_started_at": "2026-12-14T10:00:00Z",
            "html_url": "https://github.com/o/r/actions/runs/2",
        },
    ]
}
JOBS = {
    "jobs": [
        {"id": 31, "name": "test", "conclusion": "failure", "steps": [{"name": "pytest", "conclusion": "failure"}]},
        {"id": 32, "name": "lint", "conclusion": "success", "steps": []},
    ]
}
LOG = "\n".join(
    [f"2026-12-15T10:00:{i:02d}.0000000Z collecting {i}" for i in range(50)]
    + ["2026-12-15T10:01:00.0000000Z FAILED tests/test_pricing.py::test_total - assert 10619 == 10620"]
)


def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/repos/o/r/actions/runs":
        return httpx.Response(200, json=RUNS)
    if path == "/repos/o/r/actions/runs/3/jobs":
        return httpx.Response(200, json=JOBS)
    if path == "/repos/o/r/actions/jobs/31/logs":
        return httpx.Response(200, text=LOG)
    if path == "/repos/o/r/deployments":
        assert request.url.params["environment"] == "staging"
        return httpx.Response(
            200,
            json=[{"id": 9, "environment": "staging", "ref": "main", "sha": "b" * 40, "created_at": "2026-12-14"}],
        )
    if path == "/repos/o/r/deployments/9/statuses":
        return httpx.Response(200, json=[{"state": "success", "environment_url": "https://staging.example.com"}])
    return httpx.Response(404)


@pytest.fixture
def gh(monkeypatch):
    client = GitHub("o/r", httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(ci_server, "_github", client)
    return client


def test_recent_runs_are_trimmed(gh):
    runs = gh.recent_runs("main")
    assert runs[0]["commit"] == "ccccccc"
    assert runs[0]["conclusion"] == "failure"


def test_failure_details_point_at_the_error(gh):
    details = gh.failure_details(3)
    assert details["jobs_total"] == 2
    [job] = details["failed_jobs"]
    assert job["job"] == "test" and job["failed_steps"] == ["pytest"]
    assert "assert 10619 == 10620" in job["log_excerpt"]
    assert "2026-12-15T" not in job["log_excerpt"]  # timestamps stripped


def test_deployments_include_latest_state(gh):
    [deploy] = gh.deployments("staging")
    assert deploy == {
        "environment": "staging",
        "ref": "main",
        "commit": "bbbbbbb",
        "created": "2026-12-14",
        "state": "success",
        "url": "https://staging.example.com",
    }


def test_health_counts_streak_from_latest():
    summary = health(
        [
            {"status": "in_progress", "conclusion": None},
            {"status": "completed", "conclusion": "success"},
            {"status": "completed", "conclusion": "success"},
            {"status": "completed", "conclusion": "failure"},
        ]
    )
    assert summary["passing_streak"] == 2
    assert summary["pass_rate_percent"] == 67
    assert summary["in_progress"] == 1


def test_excerpt_without_errors_returns_tail():
    log = "\n".join(f"line {i}" for i in range(100))
    assert excerpt(log, 5).splitlines() == ["line 95", "line 96", "line 97", "line 98", "line 99"]


def test_unknown_path_gives_clear_error(gh):
    with pytest.raises(RuntimeError, match="Not found"):
        gh.failure_details(404)


def test_server_exposes_the_four_tools(gh):
    tools = asyncio.run(ci_server.server.list_tools())
    assert {t.name for t in tools} == {"ci_health", "recent_runs", "failure_details", "deployments"}
    result = asyncio.run(ci_server.server.call_tool("ci_health", {"branch": "main"}))
    assert "passing_streak" in str(result)
