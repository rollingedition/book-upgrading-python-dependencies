"""A small resolver for chapter 3: one version per package that fits every requirement, newest first.

It reads releases.csv and chooses package by package, the newest version that every requirement so far allows.
When a version leaves some requirement unmet, the choice is taken back and the next version is tried. That
backtracking is the whole algorithm. Extras are not installed, ranges are not merged, and no build tag is compared.
Its answer is checked against uv's in the chapter's examples.

Standard library, plus `packaging` (pinned in examples/requirements.txt) for versions, specifiers and markers.
"""
import csv
import json
from datetime import datetime
from pathlib import Path

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version


class LockError(Exception):
    """No set of versions fits. The message is the last refusal the search met."""


def read_index(path: Path, cutoff: datetime | None = None) -> dict:
    """The candidates in releases.csv by canonical name, newest first.

    With a cutoff, only releases uploaded before it are kept, as uv's exclude-newer setting does. Each candidate
    is a dict: `version` (a Version), `text` (the version as PyPI spells it) and `requires` (its Requires-Dist, as a
    list of Requirement).
    """
    index = {}
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            uploaded = datetime.fromisoformat(row["upload_time"].replace("Z", "+00:00"))
            if cutoff is not None and uploaded >= cutoff:
                continue
            requires = [Requirement(r) for r in json.loads(row["requires_dist"] or "[]")]
            index.setdefault(canonicalize_name(row["package"]), []).append(
                {"version": Version(row["version"]), "text": row["version"], "requires": requires})
    for candidates in index.values():
        candidates.sort(key=lambda c: c["version"], reverse=True)
    return index


def _applies(req: Requirement) -> bool:
    """Whether a requirement applies to this interpreter and to a plain install (no extras)."""
    if req.marker is None:
        return True
    return req.marker.evaluate({**default_environment(), "extra": ""})


def _refusal(name: str, version: Version, constraints: dict) -> str | None:
    """The first requirement that the version fails, as a sentence, or None when every requirement allows it."""
    for spec, why in constraints.get(name, []):
        if version not in spec:
            return f"{name} {version} is rejected: {why}"
    return None


def resolve(requirements: dict, index: dict, log: list | None = None) -> dict:
    """Pins for the requirements, as {name: version text}.

    `requirements` maps the project's own names to specifiers, in the order to try them, for example
    {"holidays": "", "python-dateutil": ""}. Every choice and every refusal is appended to `log` (when given) as one
    line. Raises LockError with the last refusal when no set of versions fits.
    """
    trace = log if log is not None else []
    top = {}
    for name, spec in requirements.items():
        top.setdefault(canonicalize_name(name), []).append((SpecifierSet(spec), "the project asks for it"))
    last = [""]

    def solve(queue, pins, constraints):
        queue = [n for n in queue if n not in pins]
        if not queue:
            return pins
        name, rest = queue[0], queue[1:]
        for cand in index.get(name, []):
            refusal = _refusal(name, cand["version"], constraints)
            if refusal:
                trace.append(refusal)
                last[0] = refusal
                continue
            new_constraints = {k: list(v) for k, v in constraints.items()}
            new_queue = list(rest)
            clash = None
            for req in cand["requires"]:
                if not _applies(req):
                    continue
                dep = canonicalize_name(req.name)
                why = f"{name} {cand['text']} requires {req.name}{req.specifier}"
                new_constraints.setdefault(dep, []).append((req.specifier, why))
                if dep in pins:
                    pinned = Version(pins[dep])
                    if pinned not in req.specifier:
                        clash = f"{dep} {pins[dep]} is rejected: {why}"
                elif dep not in new_queue:
                    new_queue.append(dep)
            if clash:
                trace.append(clash)
                last[0] = clash
                continue
            trace.append(f"{name} {cand['text']}: kept")
            found = solve(new_queue, {**pins, name: cand["text"]}, new_constraints)
            if found is not None:
                return found
            trace.append(f"{name} {cand['text']}: taken back, the search below it found no fit")
        return None

    found = solve(list(top), {}, top)
    if found is None:
        raise LockError(last[0] or "no candidates for the requirements")
    return found
