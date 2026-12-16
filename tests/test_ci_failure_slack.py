import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "ci_failure_slack.py"
spec = importlib.util.spec_from_file_location("ci_failure_slack", SCRIPT)
slack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slack)

INFO = {
    "displayTitle": "Add coupons",
    "headBranch": "main",
    "headSha": "abc1234def5678",
    "url": "https://github.com/acme/shop/actions/runs/42",
    "event": "push",
    "workflowName": "CI",
    "conclusion": "failure",
    "jobs": [
        {"name": "lint", "conclusion": "success", "steps": []},
        {
            "name": "test",
            "conclusion": "failure",
            "steps": [
                {"name": "Install", "conclusion": "success"},
                {"name": "Tests", "conclusion": "failure"},
            ],
        },
        {"name": "deploy", "conclusion": "timed_out", "steps": []},
    ],
}

LOG = "\n".join(
    [
        "test\tTests\t2026-12-16T10:00:00.0000000Z ##[group]Run python -m pytest -q",
        "test\tTests\t2026-12-16T10:00:00.1000000Z shell: /usr/bin/bash -e {0}",
        "test\tTests\t2026-12-16T10:00:01.0000000Z \x1b[31mFAILED tests/test_pricing.py::test_total\x1b[0m",
        "test\tTests\t2026-12-16T10:00:01.1000000Z AssertionError: assert 1998 == 1999",
        "test\tTests\t2026-12-16T10:00:01.2000000Z ##[error]Process completed with exit code 1.",
        "test\tPost job cleanup\t2026-12-16T10:00:02.0000000Z Error cleaning cache (ignored)",
    ]
)


def test_failures_lists_failed_steps_and_timed_out_jobs():
    assert slack.failures(INFO) == ["test › Tests", "deploy"]


def test_excerpt_ends_at_the_first_marked_error_and_drops_noise():
    text = slack.excerpt(LOG)
    assert text.splitlines()[-1] == "Process completed with exit code 1."
    assert "AssertionError: assert 1998 == 1999" in text
    assert "2026-12-16T" not in text and "\x1b" not in text and "shell:" not in text
    assert "cleaning cache" not in text


def test_excerpt_without_marker_uses_last_error_line():
    assert slack.excerpt(
        "job\tstep\t2026-12-16T10:00:00Z ok\njob\tstep\t2026-12-16T10:00:01Z boom: Error x\n"
    ).endswith("boom: Error x")
    assert slack.excerpt("") == ""


def test_message_has_the_essentials():
    msg = slack.build_message(INFO, "acme/shop", "dana", "boom ``` here")
    flat = json.dumps(msg, ensure_ascii=False)
    assert msg["text"] == "CI failed on main: Add coupons"
    for expected in ("acme/shop", "abc1234", "by dana", "test › Tests", INFO["url"]):
        assert expected in flat
    assert "boom ''' here" in flat  # a ``` in the log must not break the code block


def test_main_prints_without_webhook(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_REPOSITORY", "acme/shop")
    monkeypatch.delenv("SLACK_WEBHOOK_URL", raising=False)
    monkeypatch.setattr(slack, "run_info", lambda run_id, repo: INFO)
    monkeypatch.setattr(slack, "failed_log", lambda run_id, repo: LOG)
    monkeypatch.setattr(slack, "commit_author", lambda sha, repo: "dana")
    monkeypatch.setattr("sys.argv", ["x", "42"])
    assert slack.main() == 0
    assert "would be sent" in capsys.readouterr().out


def test_main_skips_runs_that_did_not_fail(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_REPOSITORY", "acme/shop")
    monkeypatch.setattr(slack, "run_info", lambda run_id, repo: {**INFO, "conclusion": "success"})
    monkeypatch.setattr("sys.argv", ["x", "42"])
    assert slack.main() == 0
    assert "nothing to report" in capsys.readouterr().out


@pytest.fixture
def fake_slack():
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/hook", received
    server.shutdown()


def test_main_posts_to_the_webhook(monkeypatch, fake_slack):
    url, received = fake_slack
    monkeypatch.setenv("GITHUB_REPOSITORY", "acme/shop")
    monkeypatch.setenv("SLACK_WEBHOOK_URL", url)
    monkeypatch.setattr(slack, "run_info", lambda run_id, repo: INFO)
    monkeypatch.setattr(slack, "failed_log", lambda run_id, repo: LOG)
    monkeypatch.setattr(slack, "commit_author", lambda sha, repo: "dana")
    monkeypatch.setattr("sys.argv", ["x", "42"])
    assert slack.main() == 0
    assert received[0]["text"] == "CI failed on main: Add coupons"
