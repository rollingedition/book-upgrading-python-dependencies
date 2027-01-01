"""Run uv and pip against the book's frozen index, offline, with nothing from this machine leaking in.

Chapter 3's examples lock and compile against the index in lib/index.py, which serves examples/data/ on 127.0.0.1.
Each example passes its own fixed port, because a lock file records the index's address. Every tool runs with a
scratch HOME and cache, no pip or uv configuration, and no Python download. The folder a tool works in is always a
temporary one that the example makes.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
import zipfile
from datetime import datetime
from pathlib import Path

from packaging.version import Version

from lib import envs, index

DATA = envs.EXAMPLES / "data"


def tool_env(home: Path) -> dict:
    """The environment for uv and pip: their own caches and config in `home`, and nothing from the user's machine."""
    return dict(os.environ,
                HOME=str(home),
                UV_CACHE_DIR=str(home / "uv-cache"),
                UV_PYTHON=sys.executable,
                UV_PYTHON_DOWNLOADS="never",
                UV_NO_PROGRESS="1",
                PIP_CACHE_DIR=str(home / "pip-cache"),
                PIP_CONFIG_FILE=os.devnull,
                PIP_DISABLE_PIP_VERSION_CHECK="1",
                PYTHONDONTWRITEBYTECODE="1")


def start_index(port: int):
    """Serve examples/data/ on 127.0.0.1:PORT. Returns the server and the index address, ending in /simple/."""
    server, base = index.serve(DATA, port)
    return server, f"{base}/simple/"


def run_tool(home: Path, args: list[str], cwd: Path, timeout: int = 60) -> subprocess.CompletedProcess:
    """Run a uv command (a list starting with `uv`, using the book's pinned uv) or a pip command (starting with
    `pip`, using the runtime's pip), in cwd, with the tool environment. Output is captured; the caller reads it."""
    if args[0] == "uv":
        command = [str(envs.uv_bin()), *args[1:]]
    else:
        command = [sys.executable, "-m", "pip", *args[1:]]
    return subprocess.run(command, cwd=cwd, env=tool_env(home), capture_output=True, text=True,
                          timeout=timeout, check=False)


def pins_from_lock(path: Path) -> dict[str, str]:
    """The pins a uv.lock file records, as {name: version}, read from its TOML. The project itself, which has no
    registry source, is left out."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {package["name"]: package["version"] for package in data["package"]
            if "version" in package and "registry" in package.get("source", {})}


def pins_from_pylock(path: Path) -> dict[str, str]:
    """The pins a pylock.toml file (PEP 751, written by pip lock) records, as {name: version}."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {package["name"]: package["version"] for package in data["packages"]}


def pins_from_requirements(path: Path) -> dict[str, str]:
    """The pins of a requirements file written by uv pip compile or pip lock: lines of name==version."""
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip().rstrip("\\").strip()
        if "==" in line:
            name, version = line.split("==", 1)
            pins[name.strip().lower().replace("_", "-")] = version.strip()
    return pins


def sha256_prefix(path: Path, length: int = 16) -> str:
    """The first hex digits of a file's SHA-256, as a short fingerprint."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:length]


def write_project(folder: Path, dependencies: list[str], name: str = "case-pair") -> Path:
    """A minimal pyproject.toml that lists the dependencies and nothing else, for uv lock."""
    folder.mkdir(parents=True, exist_ok=True)
    listed = ", ".join(f'"{d}"' for d in dependencies)
    path = folder / "pyproject.toml"
    path.write_text(
        f'[project]\nname = "{name}"\nversion = "0.0.0"\nrequires-python = ">=3.13"\ndependencies = [{listed}]\n',
        encoding="utf-8")
    return path


def clean(folder: Path) -> None:
    """Remove a folder an example made."""
    shutil.rmtree(folder, ignore_errors=True)


def wheel_sha256(name: str) -> str:
    """The full SHA-256 of a wheel shipped in examples/data/wheels/."""
    return hashlib.sha256((DATA / "wheels" / name).read_bytes()).hexdigest()


def with_first_digit_changed(digest: str) -> str:
    """The same SHA-256, with its first hex digit replaced by another one: one wrong digit and nothing else."""
    return ("1" if digest[0] != "1" else "2") + digest[1:]


def hashed_requirements(pins: list, hashes: dict) -> str:
    """A requirements file: each (name, version, wheel) pin on one line, with the hash its wheel must match."""
    return "".join(f"{name}=={version} --hash=sha256:{hashes[name]}\n" for name, version, _ in pins)


def uv_install_hashed(home: Path, requirements: Path, target: Path) -> tuple[int, str, bool]:
    """uv pip install --require-hashes from the shipped wheels, into target. Returns the exit code, the output, and
    whether a package was installed: uv leaves a .lock file in its target folder even when it installs nothing."""
    done = run_tool(home, ["uv", "pip", "install", "--no-index", "--find-links", str(DATA / "wheels"),
                           "--require-hashes", "--no-deps", "--target", str(target), "-r", str(requirements)],
                    requirements.parent)
    installed = target.exists() and any(item.name != ".lock" for item in target.iterdir())
    return done.returncode, done.stdout + done.stderr, installed


def pip_lock_pins(home: Path, work: Path, index_url: str, cutoff: str, names: list[str]) -> dict[str, str]:
    """The pins pip lock (experimental) chooses for the names at a cutoff, from the index."""
    done = run_tool(home, ["pip", "lock", "--index-url", index_url, "--uploaded-prior-to", cutoff,
                           "-o", str(work / "pylock.toml"), *names], work)
    assert done.returncode == 0, done.stderr
    return pins_from_pylock(work / "pylock.toml")


def pip_dry_run_pins(home: Path, work: Path, index_url: str, cutoff: str, names: list[str]) -> dict[str, str]:
    """The pins pip install --dry-run would install for the names at a cutoff, read from pip's --report."""
    report = work / "report.json"
    done = run_tool(home, ["pip", "install", "--dry-run", "--ignore-installed", "--index-url", index_url,
                           "--uploaded-prior-to", cutoff, "--report", str(report), *names], work)
    assert done.returncode == 0, done.stderr
    items = json.loads(report.read_text(encoding="utf-8"))["install"]
    return {item["metadata"]["name"].lower(): item["metadata"]["version"] for item in items}


def uv_compile_upgraded_pins(home: Path, work: Path, index_url: str, cutoff: str, requirements: Path) -> dict[str, str]:
    """The pins uv pip compile --upgrade chooses for a requirements.in at a cutoff."""
    output = work / "requirements.txt"
    done = run_tool(home, ["uv", "pip", "compile", str(requirements), "--default-index", index_url,
                           "--exclude-newer", cutoff, "--upgrade", "--no-header", "--python-version", "3.13",
                           "-o", str(output)], work)
    assert done.returncode == 0, done.stderr
    return pins_from_requirements(output)


def frozen_database(root: Path, before: datetime | None = None) -> Path:
    """A data folder for the frozen server: the wheels and the index (linked), and the advisory records published before
    `before`, or every record when None. Each record is copied as it is, so its `published` field decides."""
    data = root / f"db-{before is not None}"
    (data / "advisories").mkdir(parents=True)
    for name in ("wheels", "index"):
        (data / name).symlink_to(DATA / name)
    for path in sorted((DATA / "advisories").glob("*.json")):
        if before is None or datetime.fromisoformat(json.loads(path.read_text())["published"]) < before:
            shutil.copy(path, data / "advisories")
    return data


def run_audit(data: Path, args: list[str], cwd: Path, home: Path, port: int) -> dict:
    """Serve `data` on PORT, run `args` (a uv audit, or a pip-audit with its osv service) and return its exit code,
    how many entries it reports and, for pip-audit, how many packages it read and how many distinct ids it names."""
    server, base = index.serve(data, port)
    try:
        if args[0] == "uv":
            done = run_tool(home, [*args, "--service-url", f"{base}/v1", "--output-format", "json"], cwd)
            return {"exit": done.returncode, "entries": len(json.loads(done.stdout)["vulnerabilities"])}
        done = subprocess.run([sys.executable, "-m", "pip_audit", *args[1:], "-s", "osv", "--osv-url", f"{base}/v1/query",
                               "-f", "json", "--cache-dir", str(home / "pip-audit")], cwd=cwd, env=tool_env(home),
                              capture_output=True, text=True, check=False)
        read = json.loads(done.stdout)["dependencies"]
        ids = [vuln["id"] for dep in read for vuln in dep["vulns"]]
        return {"exit": done.returncode, "entries": len(ids), "packages": len(read), "distinct": len(set(ids))}
    finally:
        index.stop(server)


def metadata_only_index(root: Path, names: list[str]) -> Path:
    """A data folder for the frozen server with every final release of the named packages, at PyPI's upload times
    from release_times.csv. Each wheel holds a METADATA file and no code: enough for uv to lock, never to run."""
    data = root / "metadata-only"
    for folder in ("wheels", "index", "advisories"):
        (data / folder).mkdir(parents=True)
    with (DATA / "index" / "release_times.csv").open(encoding="utf-8", newline="") as source:
        rows = [row for row in csv.DictReader(source)
                if row["package"] in names and not Version(row["version"]).is_prerelease]
    for row in rows:
        stem = f"{row['package']}-{row['version']}"
        row |= {"filename": f"{stem}-py3-none-any.whl", "requires_python": "", "requires_dist": "[]"}
        with zipfile.ZipFile(data / "wheels" / row["filename"], "w") as wheel:
            wheel.writestr(zipfile.ZipInfo(f"{stem}.dist-info/METADATA"),
                           f"Metadata-Version: 2.1\nName: {row['package']}\nVersion: {row['version']}\n")
    with (data / "index" / "releases.csv").open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return data
