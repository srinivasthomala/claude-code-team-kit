import json
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent


def install(target: Path, *flags: str) -> str:
    out = subprocess.run(
        [sys.executable, str(KIT / "scripts" / "install.py"), str(target), *flags], capture_output=True, text=True
    )
    assert out.returncode == 0, out.stderr
    return out.stdout


def test_dry_run_changes_nothing(tmp_path):
    (tmp_path / ".git").mkdir()
    assert "Nothing was changed" in install(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == [".git"]


def test_apply_copies_kit(tmp_path):
    (tmp_path / ".git").mkdir()
    install(tmp_path, "--apply")
    assert (tmp_path / ".claude" / "agents" / "pr-reviewer.md").is_file()
    assert (tmp_path / ".github" / "workflows" / "claude-review.yml").is_file()
    assert "Fill in every section" in (tmp_path / "CLAUDE.md").read_text()
    assert "ci-status" in json.loads((tmp_path / ".mcp.json").read_text())["mcpServers"]
    assert (tmp_path / ".github" / "scripts" / "ci_failure_slack.py").is_file()
    assert "Bash(python -m pytest:*)" in (tmp_path / ".claude" / "settings.json").read_text()


def test_node_stack_gets_node_rules_and_permissions(tmp_path):
    (tmp_path / ".git").mkdir()
    install(tmp_path, "--stack", "node", "--apply")
    assert "npm test" in (tmp_path / "CLAUDE.md").read_text()
    settings = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    assert "Bash(npm test:*)" in settings["permissions"]["allow"]
    assert "hooks" in settings


def test_existing_files_are_never_overwritten(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "CLAUDE.md").write_text("ours")
    (tmp_path / ".mcp.json").write_text(json.dumps({"mcpServers": {"db": {"command": "x"}}}))
    out = install(tmp_path, "--apply")
    assert (tmp_path / "CLAUDE.md").read_text() == "ours"
    assert (tmp_path / "CLAUDE.kit.md").is_file()
    assert "CLAUDE.kit.md" in out
    assert set(json.loads((tmp_path / ".mcp.json").read_text())["mcpServers"]) == {"db", "ci-status"}


def test_refuses_non_git_folder(tmp_path):
    out = subprocess.run(
        [sys.executable, str(KIT / "scripts" / "install.py"), str(tmp_path)], capture_output=True, text=True
    )
    assert out.returncode != 0 and "not a git repository" in out.stderr


def test_gitignore_gets_secret_patterns_without_losing_lines(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".gitignore").write_text("node_modules/\n.env")
    out = install(tmp_path, "--apply")
    lines = (tmp_path / ".gitignore").read_text().splitlines()
    assert lines[:2] == ["node_modules/", ".env"]
    assert lines.count(".env") == 1
    for pattern in [".env.*", "!.env.example", "*.pem", "*.key"]:
        assert pattern in lines
    assert "merge  .gitignore" in out
    assert "already ignores" in install(tmp_path, "--apply")


def test_gitignore_is_created_if_missing(tmp_path):
    (tmp_path / ".git").mkdir()
    install(tmp_path, "--apply")
    assert ".env" in (tmp_path / ".gitignore").read_text().splitlines()


def test_example_env_stays_tracked_when_env_star_is_added_after_it(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".gitignore").write_text("!.env.example\n")
    install(tmp_path, "--apply")
    lines = (tmp_path / ".gitignore").read_text().splitlines()
    assert lines.index(".env.*") < len(lines) - 1 - lines[::-1].index("!.env.example")
