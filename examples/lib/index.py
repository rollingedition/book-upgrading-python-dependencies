"""A frozen package index and advisory service on 127.0.0.1, standard library only.

The examples point uv and pip-audit at this server instead of PyPI, so every run sees the same releases and the same
advisories, with the network off. It serves what is frozen in examples/data/:

  GET  /simple/<name>/              the project page, PEP 691 JSON or PEP 503 HTML, from index/releases.csv
  GET  /files/<wheel>               the wheel itself, for the wheels in wheels/ (else 404)
  GET  /files/<wheel>.metadata      PEP 658 core metadata: the METADATA file inside the wheel
  POST /v1/query                    OSV single query: {"package": {"name", "ecosystem"}, "version"}
  POST /v1/querybatch               OSV batch query: {"queries": [...]}
  GET  /v1/vulns/<id>               one OSV record, byte for byte as it is in advisories/

Ports: the lock files an example writes name the index's URL, so an example passes a fixed port, not 0.
"""
import csv
import fcntl
import hashlib
import html
import json
import re
import socket
import struct
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from packaging.version import InvalidVersion, Version

JSON_TYPE = "application/vnd.pypi.simple.v1+json"


def norm(name):
    """PEP 503 name normalisation: runs of -, _ and . become one hyphen, in lower case."""
    return re.sub(r"[-_.]+", "-", name).lower()


def loopback_up():
    """Bring the loopback interface up in a fresh network namespace (`unshare -rn`), so the server can bind it.

    Does nothing when loopback is already up. The examples run in a network namespace with no interfaces up.
    """
    get_flags, set_flags, up = 0x8913, 0x8914, 0x1
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        flags = struct.unpack("16sh", fcntl.ioctl(sock, get_flags, struct.pack("16sh", b"lo", 0)))[1]
        if not flags & up:
            fcntl.ioctl(sock, set_flags, struct.pack("16sh", b"lo", flags | up))


class Frozen:
    """Everything the server answers from, read once from the data folder."""

    def __init__(self, data: Path):
        """Read the wheels (hashed and their METADATA kept), the release table and the advisory records."""
        self.wheels = {}      # filename -> path of the wheel
        self.hashes = {}      # filename -> sha256 hex, computed from the file
        self.metadata = {}    # filename -> bytes of the METADATA file inside the wheel
        for path in sorted((data / "wheels").glob("*.whl")):
            raw = path.read_bytes()
            self.wheels[path.name] = path
            self.hashes[path.name] = hashlib.sha256(raw).hexdigest()
            with zipfile.ZipFile(path) as zf:
                meta = next(n for n in zf.namelist() if n.endswith(".dist-info/METADATA"))
                self.metadata[path.name] = zf.read(meta)
        self.projects = {}    # normalised name -> list of release rows
        with (data / "index" / "releases.csv").open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                self.projects.setdefault(norm(row["package"]), []).append(row)
        self.records = {}     # advisory id -> the record's bytes, as stored
        self.parsed = {}      # advisory id -> the record as a dict
        for path in sorted((data / "advisories").glob("*.json")):
            body = path.read_bytes()
            rec = json.loads(body)
            self.records[rec["id"]] = body
            self.parsed[rec["id"]] = rec

    def simple_json(self, name):
        """The PEP 691 project page: one entry per frozen wheel of the project, in version order."""
        rows = self.projects.get(norm(name))
        if rows is None:
            return None
        files = []
        for row in rows:
            entry = {
                "filename": row["filename"],
                "url": f"/files/{row['filename']}",
                "hashes": {"sha256": self.hashes[row["filename"]]},
                "requires-python": row["requires_python"] or None,
                "size": self.wheels[row["filename"]].stat().st_size,
                "upload-time": row["upload_time"],
                "yanked": False,
                "core-metadata": {"sha256": hashlib.sha256(self.metadata[row["filename"]]).hexdigest()},
            }
            files.append(entry)
        versions = sorted({r["version"] for r in rows}, key=Version)
        return {"meta": {"api-version": "1.1"}, "name": norm(name), "files": files, "versions": versions}

    def simple_html(self, name):
        """The same project page as PEP 503 HTML, for clients that do not ask for JSON."""
        data = self.simple_json(name)
        if data is None:
            return None
        lines = []
        for f in data["files"]:
            attrs = f'href="{f["url"]}#sha256={f["hashes"]["sha256"]}"'
            if f["requires-python"]:
                attrs += f' data-requires-python="{html.escape(f["requires-python"], quote=True)}"'
            attrs += f' data-dist-info-metadata="sha256={f["core-metadata"]["sha256"]}"'
            lines.append(f'    <a {attrs}>{f["filename"]}</a><br/>')
        return "<!DOCTYPE html>\n<html><body>\n" + "\n".join(lines) + "\n</body></html>\n"

    def query(self, name, version):
        """The records that affect the name and version, sorted by id."""
        hits = [rec for rid, rec in sorted(self.parsed.items()) if affects(rec, name, version)]
        return hits


def affects(rec: dict, name: str, version: str) -> bool:
    """True when an ECOSYSTEM range of the record covers `version`.

    The range is covered when the last introduced/fixed event at or below the version is an introduction. Commit
    events (GIT ranges) are skipped, since a version can't be compared with a commit. A version that does not
    parse matches nothing.
    """
    if not any(norm(a["package"]["name"]) == norm(name) for a in rec.get("affected", [])):
        return False
    try:
        v = Version(version)
    except InvalidVersion:
        return False
    for aff in rec.get("affected", []):
        for rng in aff.get("ranges", []):
            if rng.get("type") != "ECOSYSTEM":
                continue
            events = []
            for ev in rng["events"]:
                for kind, value in ev.items():
                    if kind in ("introduced", "fixed"):
                        events.append((Version("0") if value == "0" else Version(value),
                                       0 if kind == "introduced" else 1))
            at_or_below = sorted(e for e in events if e[0] <= v)
            if at_or_below and at_or_below[-1][1] == 0:
                return True
    return False


def make_handler(frozen: Frozen):
    """A request handler class bound to the loaded data."""

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "frozen-index"

        def log_message(self, *args):
            """Keep the test output clean: no line per request."""

        def _send(self, code, body, ctype):
            """Send one reply with its length, so the client knows where it ends."""
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _json(self, code, obj):
            """Send an object as JSON with sorted keys, so the same data gives the same bytes."""
            self._send(code, json.dumps(obj, sort_keys=True, indent=1), "application/json")

        def do_GET(self):
            """Answer the project pages, the wheels, their metadata and the advisory records."""
            path = self.path.split("?", 1)[0]
            m = re.fullmatch(r"/simple/([^/]+)/?", path)
            if m:
                if JSON_TYPE in (self.headers.get("Accept") or ""):
                    obj = frozen.simple_json(m.group(1))
                    if obj is None:
                        return self._send(404, "not found", "text/plain")
                    return self._send(200, json.dumps(obj, sort_keys=True, separators=(",", ":")), JSON_TYPE)
                body = frozen.simple_html(m.group(1))
                if body is None:
                    return self._send(404, "not found", "text/plain")
                return self._send(200, body, "text/html")
            m = re.fullmatch(r"/files/([^/]+?)(\.metadata)?", path)
            if m:
                name = m.group(1)
                if m.group(2):
                    if name in frozen.metadata:
                        return self._send(200, frozen.metadata[name], "text/plain")
                    return self._send(404, "no metadata", "text/plain")
                if name in frozen.wheels:
                    return self._send(200, frozen.wheels[name].read_bytes(), "application/octet-stream")
                return self._send(404, "not frozen here", "text/plain")
            m = re.fullmatch(r"/v1/vulns/([^/]+)", path)
            if m and m.group(1) in frozen.records:
                return self._send(200, frozen.records[m.group(1)], "application/json")
            return self._send(404, "not found", "text/plain")

        def do_POST(self):
            """Answer OSV's single and batch queries. Anything else is refused with 404."""
            path = self.path.split("?", 1)[0]
            size = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(size) or b"{}")
            if path == "/v1/query":
                pkg = body.get("package", {})
                if pkg.get("ecosystem") != "PyPI" or "version" not in body:
                    return self._json(200, {"vulns": []})
                return self._json(200, {"vulns": frozen.query(pkg["name"], body["version"])})
            if path == "/v1/querybatch":
                results = []
                for q in body.get("queries", []):
                    pkg = q.get("package", {})
                    hits = frozen.query(pkg.get("name", ""), q.get("version", "")) \
                        if pkg.get("ecosystem") == "PyPI" else []
                    results.append({"vulns": [{"id": h["id"], "modified": h["modified"]} for h in hits]})
                return self._json(200, {"results": results})
            return self._send(404, "not found", "text/plain")

    return Handler


class _Quiet(ThreadingHTTPServer):
    """A client that hangs up mid-reply is not an error for the examples."""

    def handle_error(self, request, client_address):
        """Drop the error quietly."""


def serve(data: Path, port: int):
    """Start the frozen server on 127.0.0.1:port in a background thread.

    Returns the server and its base URL, for example http://127.0.0.1:18080. Stop it with stop().
    """
    frozen = Frozen(data)
    server = _Quiet(("127.0.0.1", port), make_handler(frozen))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def stop(server) -> None:
    """Stop a server started by serve()."""
    server.shutdown()
    server.server_close()
