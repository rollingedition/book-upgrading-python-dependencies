#!/usr/bin/env python3
"""Write examples/data/wheels/MANIFEST.csv: one row per shipped wheel, with its hash, upload time, licence and URL.

Usage (from the book's root, with network access to pypi.org):
    python3 maintain/make_manifest.py

For each wheel in examples/data/wheels/ the script:
  - computes the file's SHA-256 from the bytes in the book;
  - asks PyPI's JSON API for the release file of the same name, and checks that PyPI's SHA-256 is the same
    (a mismatch stops the script);
  - reads the licence string and the licence files from the wheel's own METADATA and archive;
  - writes the row with PyPI's upload time and the file's URL on files.pythonhosted.org.

This script is under maintain/, outside examples/, because it reaches the network. Examples read the manifest only.
Prints counts only.
"""
import csv
import hashlib
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

BOOK = Path(__file__).resolve().parents[1]
WHEELS = BOOK / "examples" / "data" / "wheels"
COLUMNS = ["file", "sha256", "upload_time", "licence", "licence_file", "url"]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def project_and_version(filename: str) -> tuple[str, str]:
    """python_dateutil-2.9.0.post0-... gives ('python-dateutil', '2.9.0.post0') as PyPI's project name."""
    name, version = filename.split("-")[:2]
    return name.replace("_", "-").lower(), version


def pypi_file(filename: str) -> dict:
    """PyPI's record of one release file, found by its file name."""
    project, version = project_and_version(filename)
    url = f"https://pypi.org/pypi/{project}/{version}/json"
    with urllib.request.urlopen(url, timeout=60) as response:
        release = json.load(response)
    for entry in release["urls"]:
        if entry["filename"] == filename:
            return entry
    raise SystemExit(f"{filename}: PyPI lists no such file for {project} {version}")


def metadata(archive: zipfile.ZipFile) -> tuple[str, list[str]]:
    """The licence string and the licence files the wheel's METADATA names, as paths inside the archive."""
    meta_name = next(n for n in archive.namelist() if n.endswith(".dist-info/METADATA"))
    headers = archive.read(meta_name).decode("utf-8", "replace").splitlines()
    licence = ""
    files = []
    for line in headers:
        if line.startswith("License-Expression: ") and not licence:
            licence = line.split(": ", 1)[1]
        elif line.startswith("License: ") and not licence:
            licence = line.split(": ", 1)[1]
        elif line.startswith("License-File: "):
            files.append(line.split(": ", 1)[1])
    dist_info = meta_name.rsplit("/", 1)[0]
    paths = []
    for name in files:
        for candidate in (f"{dist_info}/licenses/{name}", f"{dist_info}/{name}"):
            if candidate in archive.namelist():
                paths.append(candidate)
                break
        else:
            raise SystemExit(f"{meta_name}: licence file {name} is not in the wheel")
    return licence, paths


def row(wheel: Path) -> dict:
    entry = pypi_file(wheel.name)
    local = sha256(wheel)
    if local != entry["digests"]["sha256"]:
        raise SystemExit(f"{wheel.name}: the book's copy and PyPI's SHA-256 differ")
    with zipfile.ZipFile(wheel) as archive:
        licence, licence_files = metadata(archive)
    if not licence_files:
        raise SystemExit(f"{wheel.name}: no licence file in the wheel")
    return {
        "file": wheel.name,
        "sha256": local,
        "upload_time": entry["upload_time"] + "Z",
        "licence": licence,
        "licence_file": ";".join(licence_files),
        "url": entry["url"],
    }


def main() -> int:
    rows = [row(wheel) for wheel in sorted(WHEELS.glob("*.whl"))]
    with open(WHEELS / "MANIFEST.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("wheels:", len(rows), "with a licence file:", sum(1 for r in rows if r["licence_file"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
