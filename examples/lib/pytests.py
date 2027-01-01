"""Run pytest, and snapshot tests, in a built environment, on a copy of examples/ that keeps what a run writes.

envs.run_in_env copies examples/ afresh for every run, so a snapshot that one run stores would be gone before the
next one reads it. Here the copy is made once, and each run in it sees the runs before.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from lib import envs


def copy_examples(dest: Path) -> Path:
    """A copy of examples/ at dest (which must not exist yet), for tests that write a snapshot beside themselves."""
    shutil.copytree(envs.EXAMPLES, dest, ignore=shutil.ignore_patterns("__pycache__", "wheels", ".pytest_cache", ".tmp"))
    return dest


def run_pytest(python: Path, project: Path, args: list[str], timeout: int = 90) -> subprocess.CompletedProcess:
    """Run pytest with this environment's Python, from the copy's folder, so the tests import lib from that copy.

    -p no:cacheprovider keeps .pytest_cache out of the copy, and --color=no keeps the output plain. Everything else is
    pytest's default, so a diff is cut short here as it is on a reader's machine, unless ARGS holds -vv. pytest doesn't
    cut a diff when it finds CI or BUILD_NUMBER in the environment, so both are taken out.
    """
    env = {name: value for name, value in os.environ.items() if name not in ("CI", "BUILD_NUMBER")}
    env.update(PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([str(python), "-m", "pytest", "-p", "no:cacheprovider", "--color=no", *args],
                          cwd=project, env=env, capture_output=True, text=True, timeout=timeout, check=False)


def tally(output: str) -> dict[str, int]:
    """The counts pytest and syrupy print in their summary: {"passed": 2}, {"snapshot failed": 1}, and so on.

    Only a number followed by a result word is read, so a run's duration (which follows "in") is never counted.
    """
    counts: dict[str, int] = {}
    for number, kind, result in re.findall(r"(\d+) (snapshots? )?(passed|failed|updated|generated)", output):
        key = ("snapshot " if kind else "") + result
        counts[key] = counts.get(key, 0) + int(number)
    return counts


def removed_lines(output: str) -> list[str]:
    """The lines that a snapshot diff marks as stored and not in this run, as the stored text. pytest prints each as
    "E   - 'text',", with double quotes when the text holds a single one."""
    return [found.group(2) for line in output.splitlines() if (found := re.match(r"E\s+-\s+(['\"])(.*)\1,$", line))]
