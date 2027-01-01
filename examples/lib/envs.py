"""Build library environments offline, from the wheels this book ships.

The case compares two sets of releases, so each set needs its own environment, with exactly the pinned versions
and nothing else. uv builds them from the wheels in examples/data/wheels/. Nothing reaches the network: the wheels
are shipped with the book, and uv is told to use only them.
"""
from __future__ import annotations

import importlib.metadata
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

from packaging.requirements import Requirement
from uv import find_uv_bin

EXAMPLES = Path(__file__).resolve().parents[1]
WHEELS = EXAMPLES / "data" / "wheels"
UV_VERSION = "0.14.0"

# Pin sets the case uses. uv runs with --no-deps, so each set lists every package it needs, its dependencies
# included: python-dateutil 2.9.0.post0 needs six; python-dateutil 4.0.0 needs tzdata and no longer needs six.
PINS = {
    "old": {"holidays": "0.109", "python-dateutil": "2.9.0.post0", "six": "1.17.0",
            "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    "new": {"holidays": "0.111", "python-dateutil": "4.0.0", "tzdata": "2026.6",
            "phonenumbers": "9.0.46", "sqlglot": "30.36.0", "cachetools": "8.0.0"},
    # Chapter 4's second reference: the old set, with only holidays moved.
    "h111": {"holidays": "0.111", "python-dateutil": "2.9.0.post0", "six": "1.17.0",
             "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    # As h111, with tzdata added and nothing else, to see whether tzdata changes a line by itself.
    "h111-tz": {"holidays": "0.111", "python-dateutil": "2.9.0.post0", "six": "1.17.0", "tzdata": "2026.6",
                "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    # As h111, with python-dateutil 4.0.0, which brings tzdata in and no longer needs six.
    "h111-d4": {"holidays": "0.111", "python-dateutil": "4.0.0", "tzdata": "2026.6",
                "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    "h110": {"holidays": "0.110", "python-dateutil": "4.0.0", "tzdata": "2026.6",
             "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    # python-dateutil 3.0.0 needs six and tzdata, so from h111-tz it is the only package that moves.
    "d3": {"holidays": "0.111", "python-dateutil": "3.0.0", "six": "1.17.0", "tzdata": "2026.6",
           "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    # As h111-d4, with phonenumbers 9.0.46: the two causes of chapter 4's last section, moved together.
    "h111-d4-phone": {"holidays": "0.111", "python-dateutil": "4.0.0", "tzdata": "2026.6",
                      "phonenumbers": "9.0.46", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    # Chapter 4's single moves from the old pins: each changes one package and keeps the rest as old.
    "o-phone": {"holidays": "0.109", "python-dateutil": "2.9.0.post0", "six": "1.17.0",
                "phonenumbers": "9.0.46", "sqlglot": "30.31.0", "cachetools": "7.3.3"},
    "o-sqlglot-36": {"holidays": "0.109", "python-dateutil": "2.9.0.post0", "six": "1.17.0",
                     "phonenumbers": "9.0.45", "sqlglot": "30.36.0", "cachetools": "7.3.3"},
    "o-cache": {"holidays": "0.109", "python-dateutil": "2.9.0.post0", "six": "1.17.0",
                "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "8.0.0"},
    # Chapter 4's first release that changes the report's SQL: the old pins, with sqlglot 30.32.0.
    "o-sqlglot-32": {"holidays": "0.109", "python-dateutil": "2.9.0.post0", "six": "1.17.0",
                     "phonenumbers": "9.0.45", "sqlglot": "30.32.0", "cachetools": "7.3.3"},
    # Chapter 10's two updates that merge, together: the old pins, with holidays and cachetools moved.
    "h111-cache": {"holidays": "0.111", "python-dateutil": "2.9.0.post0", "six": "1.17.0",
                   "phonenumbers": "9.0.45", "sqlglot": "30.31.0", "cachetools": "8.0.0"},
    # The pins that chapter 10's rollout switches the sites to: the new pins, with the report's sqlglot kept back.
    "rollout": {"holidays": "0.111", "python-dateutil": "4.0.0", "tzdata": "2026.6",
                "phonenumbers": "9.0.46", "sqlglot": "30.31.0", "cachetools": "8.0.0"},
}


def uv_bin() -> Path:
    """The uv that builds the environments: the one the book's own pins install, never another on the machine.
    A different uv may resolve or print differently, so its version is checked."""
    found = find_uv_bin()
    version = subprocess.run([found, "--version"], capture_output=True, text=True, check=True).stdout.split()[1]
    if version != UV_VERSION:
        raise RuntimeError(f"uv is {version}; the book's environments are built with {UV_VERSION}")
    return Path(found)


def offline_home() -> Path:
    """A scratch HOME and cache folder for uv, so no user configuration or cached index leaks into a build.
    HOME itself is kept: UV_NO_CONFIG=1 would also hide the project's own [tool.uv] table."""
    return Path(tempfile.mkdtemp(prefix="uv-home-"))


def build_env(name: str, pins: dict[str, str], root: Path) -> Path:
    """Create root/NAME with exactly these pins, and return its Python.

    --no-index and --find-links make uv read only the wheels in examples/data/wheels/. --no-deps makes it install
    exactly what is listed: a dependency left out of the pins is left out of the environment too, and the first
    import that needs it fails.
    """
    env_dir = root / name
    home = offline_home()
    try:
        env = dict(os.environ, HOME=str(home), UV_CACHE_DIR=str(home / "cache"), UV_LINK_MODE="copy",
                   UV_OFFLINE="1", UV_PYTHON_DOWNLOADS="never")
        uv = str(uv_bin())
        subprocess.run([uv, "venv", "--quiet", "--clear", "--python", sys.executable, str(env_dir)],
                       env=env, check=True)
        python = env_dir / "bin" / "python"
        wanted = [f"{package}=={version}" for package, version in sorted(pins.items())]
        subprocess.run([uv, "pip", "install", "--quiet", "--python", str(python), "--no-index", "--no-deps",
                        "--find-links", str(WHEELS), *wanted], env=env, check=True)
    finally:
        shutil.rmtree(home, ignore_errors=True)
    return python


def site_packages(python: Path) -> Path:
    """The site-packages folder of a venv, found from its Python."""
    return next(iter(sorted((python.parents[1] / "lib").glob("python*/site-packages"))))


def _top_level(package: str) -> set[str]:
    """The top-level names a runtime distribution installs: its package folder and its .dist-info folder."""
    files = importlib.metadata.distribution(package).files or []
    return {path.parts[0] for path in files if path.parts[0] != ".."}


def _closure(packages: list[str]) -> set[str]:
    """The packages named, and the ones they require without an extra, for markers that hold on this Python."""
    seen, todo = set(), list(packages)
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for text in importlib.metadata.distribution(name).requires or []:
            req = Requirement(text)
            if req.marker is None or req.marker.evaluate({"extra": ""}):
                todo.append(req.name)
    return seen


def lend_runtime(python: Path, packages: list[str]) -> None:
    """Let an environment import some packages from the runtime, and no others.

    Each package, and what it requires, is linked into a folder that a .pth file adds to the environment's path.
    The environment's own packages come first on the path, so a version it pins always wins; the runtime holds
    releases the case doesn't pin (python-dateutil 4.0.0, for one), and those must not leak in.
    """
    runtime = Path(sysconfig.get_paths()["purelib"])
    folder = python.parents[1] / "lent"
    folder.mkdir(exist_ok=True)
    for package in sorted(_closure(packages)):
        for top in _top_level(package):
            link = folder / top
            if not link.exists():
                link.symlink_to(runtime / top)
    (site_packages(python) / "lent_from_runtime.pth").write_text(f"{folder}\n", encoding="utf-8")


def unlend_runtime(python: Path) -> None:
    """Remove what lend_runtime added, so the environment is as it was built."""
    shutil.rmtree(python.parents[1] / "lent", ignore_errors=True)
    (site_packages(python) / "lent_from_runtime.pth").unlink(missing_ok=True)


def run_with_flags(python: Path, flags: list[str], target: list[str], timeout: int = 90) -> subprocess.CompletedProcess:
    """Run this environment's Python with its own options first, such as ["-W", "error::DeprecationWarning"].

    TARGET is a script path inside examples/ (run from the copy), or ["-c", CODE]. The copy's folder is the working
    folder, so `import lib` and the case's modules resolve as they do in run_in_env. Nothing is printed from here:
    the caller decides what a stderr line may show.
    """
    with tempfile.TemporaryDirectory(prefix="examples-") as tmp:
        copy = Path(tmp) / "examples"
        shutil.copytree(EXAMPLES, copy, ignore=shutil.ignore_patterns("__pycache__", "wheels", ".pytest_cache", ".tmp"))
        env = dict(os.environ)
        env.setdefault("PYTHONHASHSEED", "0")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        where = target if target[0] == "-c" else [str(copy / target[0]), *target[1:]]
        return subprocess.run([str(python), *flags, *where], cwd=copy, env=env,
                              capture_output=True, text=True, timeout=timeout, check=False)


def run_in_env(python: Path, script: str, args: list[str] | None = None, timeout: int = 90) -> subprocess.CompletedProcess:
    """Run examples/SCRIPT with this environment's Python, in a copy of examples/.

    The copy means nothing the run writes lands in the book; it leaves out the wheels, which no script reads. PYTHONHASHSEED is fixed (0 unless set), so output
    that depends on set or dict order shows up as a difference between two runs.
    """
    with tempfile.TemporaryDirectory(prefix="examples-") as tmp:
        copy = Path(tmp) / "examples"
        shutil.copytree(EXAMPLES, copy, ignore=shutil.ignore_patterns("__pycache__", "wheels", ".pytest_cache", ".tmp"))
        env = dict(os.environ)
        env.setdefault("PYTHONHASHSEED", "0")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run([str(python), str(copy / script), *(args or [])], cwd=copy, env=env,
                              capture_output=True, text=True, timeout=timeout, check=False)
