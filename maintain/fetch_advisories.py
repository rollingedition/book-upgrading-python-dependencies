"""Fetch the OSV records that chapter 9's frozen advisories use, unedited, into examples/data/advisories/.

Maintainers only: it needs api.osv.dev. Each file is the response body exactly as OSV sent it; the script only checks
that it parses as JSON and that its id is the one asked for. Records are not edited, so a changed record shows up as
a changed file in review.

Usage: python3 maintain/fetch_advisories.py
"""
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "examples" / "data" / "advisories"
OSV_URL = "https://api.osv.dev/v1/vulns/{}"

# idna 3.3 and pygments 2.7.4: each advisory as its GitHub record and its PyPA record.
IDS = [
    "GHSA-jjg7-2v4v-x38h", "GHSA-65pc-fj4g-8rjx", "PYSEC-2024-60", "PYSEC-2026-215",
    "GHSA-mrwq-x4v8-fh7p", "GHSA-5239-wwwm-4pmq", "PYSEC-2023-117", "PYSEC-2026-2987",
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for vid in IDS:
        with urllib.request.urlopen(OSV_URL.format(vid), timeout=60) as resp:
            body = resp.read()
        record = json.loads(body)
        if record.get("id") != vid:
            raise SystemExit(f"OSV answered for {record.get('id')!r}, not {vid!r}")
        (OUT / f"{vid}.json").write_bytes(body)
        print(f"{vid}: {len(body)} bytes")


if __name__ == "__main__":
    main()
