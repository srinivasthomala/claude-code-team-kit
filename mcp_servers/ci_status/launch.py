#!/usr/bin/env python3
"""Start the ci-status MCP server, installing its dependencies on first use.

Used by the Claude Code plugin, so teammates do not have to pip install anything. If this
Python already has the packages, the server starts right away. Otherwise a private virtual
environment is created once in TEAM_KIT_DATA (the plugin's data folder) and reused after.

Standard library only. Everything it prints goes to stderr: stdout is the MCP channel.
"""

import os
import subprocess
import sys
import venv
from pathlib import Path

REQUIREMENTS = ["mcp>=2.3,<3", "httpx>=0.27"]
SERVER = Path(__file__).resolve().parent / "server.py"


def has_packages(python: str) -> bool:
    check = subprocess.run([python, "-c", "import mcp.server.mcpserver, httpx"], capture_output=True)
    return check.returncode == 0


def venv_python(folder: Path) -> Path:
    return folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ensure_venv(folder: Path) -> str:
    python = venv_python(folder)
    marker = folder / "requirements.txt"
    if python.is_file() and marker.is_file() and marker.read_text() == "\n".join(REQUIREMENTS):
        return str(python)
    print(f"ci-status: installing {', '.join(REQUIREMENTS)} into {folder} (first run only)", file=sys.stderr)
    venv.EnvBuilder(with_pip=True, clear=True).create(folder)
    subprocess.run(
        [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *REQUIREMENTS],
        stdout=sys.stderr,
        check=True,
    )
    marker.write_text("\n".join(REQUIREMENTS))
    return str(python)


def main() -> int:
    python = sys.executable
    if not has_packages(python):
        data = os.environ.get("TEAM_KIT_DATA") or str(Path.home() / ".cache" / "claude-team-kit")
        python = ensure_venv(Path(data) / "venv")
    return subprocess.run([python, str(SERVER)]).returncode


if __name__ == "__main__":
    sys.exit(main())
