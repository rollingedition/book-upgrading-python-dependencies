"""Record DuckDB's MERGE results on 1.5.2, 2.0.0 and 2.0.1, each run in its own environment from the PyPI wheel.

For each version: the wheel is fetched from PyPI's file index, its SHA-256 is checked against the index's digest, it is
installed alone (no dependencies) into a fresh virtual environment, and recordings/duckdb_merge_probe.py runs there.
The results go to examples/data/recorded/duckdb/results.json with the wheel names and hashes. The wheels (about
25 MB each) stay out of the book, which pushes in files under 20 MB.

Run it from the book's root with a Python 3.13 and uv on the PATH (or UV=/path/to/uv):

    RE_SCRATCH=/path/to/scratch python3 recordings/record_duckdb.py
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so recorded.py, beside this file, imports

from recorded import BOOK, Recording  # noqa: E402

VERSIONS = ["1.5.2", "2.0.0", "2.0.1"]
PROBE = BOOK / "recordings" / "duckdb_merge_probe.py"
UV = os.environ.get("UV") or shutil.which("uv") or "uv"
WORK = Path(os.environ.get("RE_SCRATCH", str(Path.home() / "scratch"))) / "duckdb-envs"
PYTHON_TAGS = ("cp313-cp313", "cp312-abi3", "py3-none", "cp313-abi3")


def wheel_for(version: str) -> dict:
    """The x86_64 manylinux wheel for this Python, from PyPI's JSON: its name, URL and SHA-256 digest."""
    with urllib.request.urlopen(f"https://pypi.org/pypi/duckdb/{version}/json", timeout=60) as reply:
        files = json.load(reply)["urls"]
    for tag in PYTHON_TAGS:
        for entry in files:
            name = entry["filename"]
            if tag in name and "manylinux" in name and "x86_64" in name and name.endswith(".whl"):
                return {"filename": name, "url": entry["url"], "sha256": entry["digests"]["sha256"]}
    raise RuntimeError(f"no wheel for duckdb {version} that fits Python 3.13 on x86_64 Linux")


def fetch(wheel: dict) -> Path:
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / wheel["filename"]
    if not path.exists():
        with urllib.request.urlopen(wheel["url"], timeout=300) as reply:
            path.write_bytes(reply.read())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != wheel["sha256"]:
        raise RuntimeError(f"{path.name}: SHA-256 {digest} is not the index's {wheel['sha256']}")
    return path


def probe(version: str, wheel: Path) -> dict:
    env = WORK / f"env-{version}"
    if env.exists():
        shutil.rmtree(env)
    subprocess.run([UV, "venv", "--python", sys.executable, "--quiet", str(env)], check=True)
    python = env / "bin" / "python"
    subprocess.run([UV, "pip", "install", "--quiet", "--no-deps", "--python", str(python), str(wheel)],
                   check=True)
    reply = subprocess.run([str(python), "-I", str(PROBE)], check=True, capture_output=True, text=True)
    return json.loads(reply.stdout.strip().splitlines()[-1])


def main() -> None:
    results = {}
    for version in VERSIONS:
        wheel_info = wheel_for(version)
        wheel = fetch(wheel_info)
        seen = probe(version, wheel)
        if seen["duckdb"] != version:
            raise RuntimeError(f"the environment for {version} imported duckdb {seen['duckdb']}")
        results[version] = {"wheel": wheel_info["filename"], "wheel_sha256": wheel_info["sha256"],
                            "duckdb": seen["duckdb"], "shapes": seen["shapes"]}
        print(f"probed duckdb {version}")
    probe_sha = hashlib.sha256(PROBE.read_bytes()).hexdigest()
    with Recording("duckdb", model="none: DuckDB runs SQL, no model",
                   model_version="duckdb " + ", ".join(VERSIONS), prompt_sha256=probe_sha) as out:
        (out / "results.json").write_text(json.dumps(results, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        shutil.copy(PROBE, out / "probe.py")


if __name__ == "__main__":
    main()
