import json
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PLUGIN = KIT / "plugin"
sys.path.insert(0, str(KIT / "mcp_servers" / "ci_status"))

import launch  # noqa: E402


def test_plugin_is_in_sync_with_the_kit():
    out = subprocess.run(
        [sys.executable, str(KIT / "scripts" / "build_plugin.py"), "--check"], capture_output=True, text=True
    )
    assert out.returncode == 0, out.stdout


def test_marketplace_points_at_the_plugin():
    market = json.loads((KIT / ".claude-plugin" / "marketplace.json").read_text())
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    (entry,) = market["plugins"]
    assert entry["name"] == manifest["name"] == "team-kit"
    assert (KIT / entry["source"] / ".claude-plugin" / "plugin.json").is_file()


def test_plugin_hooks_and_mcp_use_plugin_paths():
    hooks = (PLUGIN / "hooks" / "hooks.json").read_text()
    mcp = json.loads((PLUGIN / ".mcp.json").read_text())["mcpServers"]["ci-status"]
    assert "${CLAUDE_PLUGIN_ROOT}/hooks/guard.py" in hooks and "CLAUDE_PROJECT_DIR" not in hooks
    assert mcp["args"] == ["${CLAUDE_PLUGIN_ROOT}/mcp_servers/ci_status/launch.py"]
    assert mcp["env"]["TEAM_KIT_DATA"] == "${CLAUDE_PLUGIN_DATA}"


def test_setup_skill_files_exist():
    skill = (PLUGIN / "skills" / "setup" / "SKILL.md").read_text(encoding="utf-8")
    for rel in [
        "templates/python/CLAUDE.md",
        "templates/node/CLAUDE.md",
        "templates/node/permissions.json",
        "templates/github/claude-review.yml",
        "templates/github/ci-failure-slack.yml",
        "templates/github/ci_failure_slack.py",
        "agents/pr-reviewer.md",
    ]:
        assert (PLUGIN / rel).is_file(), rel
        assert (
            "${CLAUDE_PLUGIN_ROOT}/" + rel.replace("python", "STACK").replace("node", "STACK") in skill or rel in skill
        )


def test_launcher_reuses_a_finished_venv(tmp_path, monkeypatch):
    folder = tmp_path / "venv"
    python = launch.venv_python(folder)
    python.parent.mkdir(parents=True)
    python.write_text("")
    (folder / "requirements.txt").write_text("\n".join(launch.REQUIREMENTS))
    monkeypatch.setattr(launch.venv, "EnvBuilder", lambda **kw: (_ for _ in ()).throw(AssertionError("rebuilt")))
    assert launch.ensure_venv(folder) == str(python)


def test_launcher_rebuilds_an_unfinished_venv(tmp_path, monkeypatch):
    calls = []

    class Builder:
        def __init__(self, **kw):
            pass

        def create(self, folder):
            folder.mkdir(parents=True)
            calls.append("create")

    monkeypatch.setattr(launch.venv, "EnvBuilder", Builder)
    monkeypatch.setattr(launch.subprocess, "run", lambda *a, **kw: calls.append("pip"))
    launch.ensure_venv(tmp_path / "venv")  # no requirements.txt marker: install was interrupted
    assert calls == ["create", "pip"]
    assert (tmp_path / "venv" / "requirements.txt").read_text() == "\n".join(launch.REQUIREMENTS)
