"""Checks that compare two releases without running either one.

- `ast_surface` and `ast_diff`: the public names of a package read from its source with `ast`. Nothing is imported,
  so a module that fails on import still has a surface.
- `griffe_breakages`: griffe's list of breaking changes between two unpacked wheels. griffe reads the source too, and
  the load is done with `allow_inspection=False`, so nothing is imported here either.
- `advisory_matches` and `smallest_fix`: which frozen advisories a version falls under, and the lowest release above a
  pin that none of them covers. Both use the same range rule as the frozen server (lib/index.py).

Standard library, plus `griffe` and `packaging`.
"""
import ast
import zipfile
from pathlib import Path

import griffe
from packaging.version import Version

from .index import affects, norm

WHEELS = Path(__file__).resolve().parents[1] / "data" / "wheels"


def unpack_wheel(wheel: str, dest: Path) -> Path:
    """Unpack a shipped wheel (a zip file) into dest, and return dest. Nothing in it is run or imported."""
    dest.mkdir(parents=True, exist_ok=True)
    zipfile.ZipFile(WHEELS / wheel).extractall(dest)
    return dest


def ast_surface(pkg_dir: Path) -> dict:
    """Public functions, classes, their bases, and their public methods, by dotted name.

    A function maps to ("def", its argument names). A class maps to ("class", its base expressions). A method maps
    to ("method", its argument names). Names with a leading underscore are left out, except the few dunder methods
    a caller can reach.
    """
    keep_dunder = {"__copy__", "__setstate__", "__init__"}
    out = {}
    base = pkg_dir.name
    for path in sorted(pkg_dir.rglob("*.py")):
        rel_parts = [base, *path.relative_to(pkg_dir).with_suffix("").parts]
        if rel_parts[-1] == "__init__":
            rel_parts = rel_parts[:-1]
        if any(p.startswith("_") for p in rel_parts[1:]):
            continue
        module = ".".join(rel_parts)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                out[f"{module}.{node.name}"] = ("def", tuple(a.arg for a in node.args.args))
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                out[f"{module}.{node.name}"] = ("class", tuple(ast.unparse(b) for b in node.bases))
                for member in node.body:
                    if isinstance(member, ast.FunctionDef) and (
                            not member.name.startswith("_") or member.name in keep_dunder):
                        key = f"{module}.{node.name}.{member.name}"
                        out[key] = ("method", tuple(a.arg for a in member.args.args))
    return out


def ast_diff(old: dict, new: dict) -> dict:
    """What changed between two surfaces: names removed, names added, and names whose signature changed."""
    removed = sorted(set(old) - set(new))
    added = sorted(set(new) - set(old))
    changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
    return {"removed": removed, "added": added, "changed": changed}


def griffe_breakages(dir_a: Path, dir_b: Path) -> list:
    """griffe's breaking changes from the first unpacked wheel to the second, as sorted "path: kind" strings.

    Each folder holds one top-level package (the wheel's root). Nothing is imported: the load is static.
    """
    name = next(p.name for p in sorted(dir_a.iterdir()) if (p / "__init__.py").exists())
    old = griffe.load(name, search_paths=[str(dir_a)], allow_inspection=False, resolve_aliases=False)
    new = griffe.load(name, search_paths=[str(dir_b)], allow_inspection=False, resolve_aliases=False)
    found = griffe.find_breaking_changes(old, new)
    return sorted(f"{change.obj.path}: {change.kind.value}" for change in found)


def advisory_matches(records: list, name: str, version: str) -> list:
    """The ids of the records that cover this name and version, sorted.

    A version outside the frozen list is still matched by range, but the list of releases in release_times.csv is
    what smallest_fix searches, so a gap there is a gap in the answer.
    """
    return sorted(r["id"] for r in records if norm(name) == norm(r["affected"][0]["package"]["name"])
                  and affects(r, name, version))


def smallest_fix(records: list, name: str, old: str, versions: list) -> str | None:
    """The lowest version above `old` that no record covers, or None if every version above it is covered.

    `versions` are the candidate releases (release_times.csv, final releases only, as the caller filters them).
    Versions at or below the pin are not fixes and are not considered.
    """
    later = sorted((v for v in versions if Version(v) > Version(old)), key=Version)
    for v in later:
        if not advisory_matches(records, name, v):
            return v
    return None
