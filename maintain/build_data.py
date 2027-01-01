"""Build the frozen index tables in examples/data/index/ from PyPI's public index.

Maintainers only. No example runs this, and it needs pypi.org (or a folder of saved simple-index JSON files).

Writes two tables:
  examples/data/index/releases.csv       one row per frozen wheel in examples/data/wheels/
  examples/data/index/release_times.csv  every release of idna and pygments: the earliest upload of its files

Each frozen wheel's SHA-256 must equal the hash PyPI lists for that file; the script stops at the first mismatch,
so the tables can only describe files that PyPI itself published.

Usage:
  python3 maintain/build_data.py                  read pypi.org
  python3 maintain/build_data.py --offline DIR    read DIR/<name>.json (PyPI's simple JSON, saved earlier)
"""
import argparse
import csv
import hashlib
import json
import pathlib
import re
import urllib.request
import zipfile
from email import message_from_bytes

from packaging.version import Version

ROOT = pathlib.Path(__file__).resolve().parent.parent
WHEELS = ROOT / "examples" / "data" / "wheels"
INDEX = ROOT / "examples" / "data" / "index"
SIMPLE_URL = "https://pypi.org/simple/{}/"
ACCEPT = "application/vnd.pypi.simple.v1+json"
TIMES_PACKAGES = ["idna", "pygments"]


def norm(name):
    """PEP 503 name normalisation: runs of -, _ and . become one hyphen, lower case."""
    return re.sub(r"[-_.]+", "-", name).lower()


def simple_json(name, offline):
    """PyPI's PEP 691 project page for one name, from the network or from a saved copy."""
    if offline is not None:
        return json.loads((offline / f"{norm(name)}.json").read_text(encoding="utf-8"))
    req = urllib.request.Request(SIMPLE_URL.format(norm(name)), headers={"Accept": ACCEPT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def wheel_facts(path):
    """Name, version, Requires-Python and Requires-Dist, read from the wheel's own METADATA file."""
    name, version = path.name.split("-")[0:2]
    with zipfile.ZipFile(path) as zf:
        meta_name = next(n for n in zf.namelist() if n.endswith(".dist-info/METADATA"))
        meta = message_from_bytes(zf.read(meta_name))
    return {
        "package": norm(name),
        "version": version,
        "requires_python": meta.get("Requires-Python") or "",
        "requires_dist": meta.get_all("Requires-Dist") or [],
    }


def build_releases(offline):
    """One row per frozen wheel. Its hash must match PyPI's list for the same filename."""
    rows = []
    projects = {}
    for path in sorted(WHEELS.glob("*.whl")):
        facts = wheel_facts(path)
        name = facts["package"]
        if name not in projects:
            projects[name] = simple_json(name, offline)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        entry = next((f for f in projects[name]["files"] if f["filename"] == path.name), None)
        if entry is None or entry["hashes"]["sha256"] != digest:
            raise SystemExit(f"hash of {path.name} does not match PyPI's list")
        rows.append({
            "package": name,
            "version": facts["version"],
            "filename": path.name,
            "upload_time": entry["upload-time"],
            "requires_python": facts["requires_python"],
            "requires_dist": json.dumps(facts["requires_dist"]),
        })
    rows.sort(key=lambda r: (r["package"], Version(r["version"])))
    return rows


def file_version(filename):
    """The version a distribution file belongs to: wheels spell it second, sdists after the last hyphen."""
    if filename.endswith(".whl"):
        return filename.split("-")[1]
    stem = re.sub(r"\.(tar\.gz|tar\.bz2|tar\.xz|zip|tgz)$", "", filename)
    return stem.rsplit("-", 1)[1]


def build_release_times(offline):
    """Every release of the packages in TIMES_PACKAGES, pre-releases included. A release's time is the earliest
    upload of its wheels and source distributions."""
    rows = []
    for name in TIMES_PACKAGES:
        first = {}
        for f in simple_json(name, offline)["files"]:
            if not f["filename"].endswith((".whl", ".tar.gz", ".tar.bz2", ".tar.xz", ".zip")):
                continue  # eggs and installers: not what pip or uv would install
            version = file_version(f["filename"])
            first[version] = min(first.get(version, f["upload-time"]), f["upload-time"])
        for version in sorted(first, key=Version):
            rows.append({"package": name, "version": version, "upload_time": first[version]})
    return rows


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", type=pathlib.Path, default=None)
    args = ap.parse_args()
    INDEX.mkdir(parents=True, exist_ok=True)
    releases = build_releases(args.offline)
    write_csv(INDEX / "releases.csv",
              ["package", "version", "filename", "upload_time", "requires_python", "requires_dist"], releases)
    times = build_release_times(args.offline)
    write_csv(INDEX / "release_times.csv", ["package", "version", "upload_time"], times)
    print(f"releases.csv: {len(releases)} rows; release_times.csv: {len(times)} rows")


if __name__ == "__main__":
    main()
