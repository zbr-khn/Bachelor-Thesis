"""CLI subprocess smoke tests."""

from __future__ import annotations

import os
import subprocess
import sys


def test_cli_help() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "study_planner", "--help"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert "--auto-approve" in completed.stdout


def test_cli_demo(tmp_path: object) -> None:
    environment = os.environ.copy()
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "study_planner",
            "--demo",
            "--mode",
            "rule",
            "--auto-approve",
            "--no-save",
        ],
        check=False,
        capture_output=True,
        text=True,
        env=environment,
    )
    assert completed.returncode == 0
    assert "Plan status: passed" in completed.stdout
