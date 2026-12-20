# this_file: tests/test_dimjournal.py
"""Installed commands and module entry point."""

import subprocess
import sys
from importlib.metadata import distribution

from dimjournal import __version__
from dimjournal.cli import main


def test_installed_commands_share_main() -> None:
    package = distribution("dimjournal")
    assert package.version == __version__
    scripts = {ep.name: ep.load() for ep in package.entry_points if ep.group == "console_scripts"}
    assert scripts["dimj"] is scripts["dimjournal"] is main


def test_module_runs_modern_cli() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "dimjournal", "--help"],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    assert "sref" in result.stdout
