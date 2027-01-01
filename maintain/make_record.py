#!/usr/bin/env python3
"""Rebuild the record of dependency updates from the public book repositories.

Usage:
    python3 maintain/make_record.py CLONES_DIR [--open]

This file lives in the book's maintain/ folder, outside examples/, so that no
example ever touches GitHub. Run it from the book's root.

CLONES_DIR holds one clone per book, named book-SLUG, made with
    git clone --filter=blob:none https://github.com/rollingedition/book-SLUG.git
Only git and the standard library are used. The script reads the history of
each clone's main branch. With --open it also asks git for the pull requests
that still have a merge ref (refs/pull/N/merge) and writes open.csv from them.
It never calls GitHub's API.

Writes updates.csv (and open.csv with --open) to examples/data/record/. Prints
counts only.
"""
import csv
import datetime
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

SLUGS = [
    "agent-harnesses", "business-intelligence-with-agents",
    "causal-inference-for-data-scientists", "context-engineering",
    "data-governance-as-code", "document-parsing-and-extraction",
    "evaluating-llm-applications", "experimentation-and-ab-testing",
    "language-models-from-the-ground-up", "machine-learning-with-tabular-data",
    "model-context-protocol-in-practice", "observability-for-llm-applications",
    "open-table-formats", "primer-on-search-relevance",
    "securing-llm-applications-and-agents", "small-open-models",
    "time-series-forecasting",
]
PIN_FILE = "examples/requirements.txt"   # the only file Renovate pins (renovate.json)
WINDOW = (datetime.date(2026, 10, 21), datetime.date(2026, 12, 31))  # UTC, inclusive
PIN_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]*\])?==([^\s;#\\]+)")
RELEASE_RE = re.compile(r"^(?:\d+!)?(\d+(?:\.\d+)*)")
CODE_RE = re.compile(r"^examples/.*\.py$")
OUTPUT_RE = re.compile(r"^examples/.*\.out$|^examples/figures/|^examples/data/recorded/")
TEXT_RE = re.compile(r"^(chapters/|narration/|README\.md$|skill\.md$|concepts\.toml$)")

# Hand-read causes for the updates that changed example code or output (see CARD.md).
# Keys: (book slug, pull request). Values: {package: (cause, one-line note)}.
MANUAL = {
    ("business-intelligence-with-agents", 54): {
        "sqlglot": ("library", "sqlglot 30.40.0 reports deep nesting as a ParseError caused by RecursionError; the guard keeps its refusal (code only)"),
    },
    ("business-intelligence-with-agents", 44): {
        "duckdb": ("library", "duckdb 2.0.1: a longer avg() error changed a model prompt (DABstep task 70); the database version line moved too"),
        "sqlglot": ("library", "sqlglot 30.36.0: the SIMILAR TO refusal text in the replay-guard output changed"),
    },
    ("data-governance-as-code", 111): {
        "phonenumbers": ("library", "phonenumbers 9.0.46 moves five detection counts (PHONE_NUMBER 384 to 387) and the figure that plots them"),
    },
    ("data-governance-as-code", 95): {
        "duckdb": ("library", "duckdb 2.0.1: a cast in a consent semi-join no longer sees a row that the filter drops (one output line)"),
    },
    ("data-governance-as-code", 4): {
        "cryptography": ("unclear", "Security-advisory update; the changed output lines are about Presidio's recognizers, none is traced to cryptography"),
        "presidio-analyzer": ("library", "presidio-analyzer 2.2.365 adds UuidRecognizer: recognizers loaded 16 to 17 in the offline-engine output"),
        "presidio-anonymizer": ("unclear", "Moved with presidio-analyzer; no changed output is traced to it"),
    },
    ("document-parsing-and-extraction", 10): {
        "rapidocr": ("library", "rapidocr 3.10.1 moves two recorded OCR numbers (640 px CER 9.4% to 8.5%; sideways photo 74.6% to 75.4%) and a figure"),
    },
    ("language-models-from-the-ground-up", 57): {
        "tokenizers": ("library", "tokenizers 1.0.0 needs .compile() before encoding and adds tokenize(); four example scripts changed, no output moved"),
    },
    ("machine-learning-with-tabular-data", 11): {
        "xgboost-cpu": ("library", "xgboost-cpu 3.5.0 moves the XGBoost AUCs in two outputs (within-month 0.562 to 0.545) and two comparisons' verdicts"),
    },
    ("model-context-protocol-in-practice", 74): {
        "mcp": ("library", "mcp 2.4.1: the SDK's error code for missing arguments goes from -32603 to -32602; schema titles drop out of printed schemas"),
        "mcp-types": ("unclear", "Moved with mcp; the changed output lines cannot be split between the two"),
    },
    ("observability-for-llm-applications", 64): {
        "mcp": ("library", "mcp 2.4.1 names a read timeout RequestTimeoutError, so error.type changes in the printed outputs and in the example's filter"),
        "mcp-types": ("unclear", "Moved with mcp; no changed line can be split between the two"),
        "opentelemetry-sdk": ("library", "opentelemetry-sdk 1.46.2 moves the logs module from sdk._logs to sdk.logs; the example's import changes"),
        "opentelemetry-semantic-conventions": ("library", "semantic-conventions 0.67b2 provides schema 1.45.0: the 'highest schema' output goes from 1.44.0 to 1.45.0"),
        "opentelemetry-api": ("unclear", "Moved with the OpenTelemetry packages; no changed line is traced to it"),
        "opentelemetry-exporter-http-transport": ("unclear", "Moved with the OpenTelemetry packages; no changed line is traced to it"),
        "opentelemetry-exporter-otlp-common": ("unclear", "Moved with the OpenTelemetry packages; no changed line is traced to it"),
        "opentelemetry-exporter-otlp-proto-common": ("unclear", "Moved with the OpenTelemetry packages; no changed line is traced to it"),
        "opentelemetry-exporter-otlp-proto-http": ("unclear", "Moved with the OpenTelemetry packages; no changed line is traced to it"),
        "opentelemetry-instrumentation": ("unclear", "Moved with the OpenTelemetry packages; no changed line is traced to it"),
        "opentelemetry-proto": ("unclear", "Moved with the OpenTelemetry packages; no changed line is traced to it"),
    },
    ("observability-for-llm-applications", 41): {
        "tokenizers": ("library", "tokenizers 1.0.0 needs .compile() before encoding; the locale counter in lib/tokens.py compiles it, no output moved"),
    },
    ("observability-for-llm-applications", 34): {
        "openai": ("ours", "Our own change; the diff does not tie it to openai 3.66.0: live-call spans moved onto the message's virtual clock (lib/dayrun.py, lib/tools.py)"),
    },
    ("observability-for-llm-applications", 23): {
        "openinference-semantic-conventions": ("version line only", "The only changed output line is the version the example prints: 0.1.47 to 0.1.48"),
    },
    ("observability-for-llm-applications", 14): {
        "openinference-semantic-conventions": ("version line only", "The only changed output line is the version the example prints: 0.1.46 to 0.1.47"),
    },
    ("open-table-formats", 30): {
        "deltalake": ("library", "deltalake 1.7.0 drops variantType from the reader features printed by the feature check"),
        "duckdb": ("library", "duckdb 2.0.1: a MERGE with a repeated key no longer errors (duplicate-source-keys output); the extension hash moves too"),
    },
}
# Changed in its own merge, but no pin move reached main, so it has no rows (see CARD.md):
#   ("time-series-forecasting", 44): our own new test; cause "ours".


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout


def pins(repo, rev):
    try:
        text = git(repo, "show", f"{rev}:{PIN_FILE}")
    except subprocess.CalledProcessError:
        return {}
    out = {}
    for line in text.splitlines():
        m = PIN_RE.match(line)
        if m:
            out[re.sub(r"[-_.]+", "-", m.group(1)).lower()] = m.group(3)
    return out


def moves(old, new):
    return [(k, old[k], new[k]) for k in sorted(new) if k in old and old[k] != new[k]]


def release(version):
    m = RELEASE_RE.match(version)
    if not m:
        return None
    parts = [int(x) for x in m.group(1).split(".")]
    return (parts + [0, 0, 0])[:3]


def jump(old, new):
    """major, minor or patch: the first of the first three release numbers that differs.
    other: no numeric release, or the first three numbers are equal (only a pre-, post-,
    dev or local suffix, or a 4th-or-later number, differs). Direction is not recorded."""
    a, b = release(old), release(new)
    if a is None or b is None:
        return "other"
    for i, name in enumerate(("major", "minor", "patch")):
        if a[i] != b[i]:
            return name
    return "other"


def pr_number(subject):
    m = re.match(r"^Merge pull request #(\d+) ", subject) or re.search(r"\(#(\d+)\)$", subject)
    return int(m.group(1)) if m else None


def utc_date(epoch):
    return datetime.datetime.fromtimestamp(int(epoch), datetime.timezone.utc).date()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    clones = Path(sys.argv[1])
    # The record lives in the book, not beside this script in maintain/.
    here = Path(__file__).resolve().parents[1] / "examples" / "data" / "record"
    rows, seen_changed, zero_net, stats = [], {}, [], Counter()
    pr_diff_moves = 0
    pr_diff_prs = 0
    for slug in SLUGS:
        repo = clones / f"book-{slug}"
        log = git(repo, "log", "--first-parent", "--format=%H%x09%P%x09%ct%x09%s", "origin/main")
        for line in log.splitlines():
            commit, parents, ct, subject = line.split("\t", 3)
            day = utc_date(ct)
            if not (WINDOW[0] <= day <= WINDOW[1]):
                continue
            parents = parents.split()
            first = parents[0] if parents else None
            files = git(repo, "diff", "--name-only", "--no-renames", first, commit).split("\n") if first else []
            files = [f for f in files if f]
            changed_code = any(CODE_RE.match(f) for f in files)
            changed_outputs = any(OUTPUT_RE.match(f) for f in files)
            changed_text = any(TEXT_RE.match(f) for f in files)
            pr = pr_number(subject)
            # The pull request's own diff (against where its branch began), for the counts only.
            own = []
            if len(parents) == 2:
                base = git(repo, "merge-base", parents[0], parents[1]).strip()
                own = moves(pins(repo, base), pins(repo, parents[1]))
                if own:
                    pr_diff_prs += 1
                    pr_diff_moves += len(own)
                    if changed_code or changed_outputs:
                        stats["updates_changing_code_or_outputs"] += 1
            net = moves(pins(repo, first), pins(repo, commit)) if first else []
            if not net:
                if own:
                    zero_net.append((slug, pr, len(own), changed_code or changed_outputs))
                continue
            if pr is None:
                stats["pin_moves_without_pr_number"] += len(net)
                continue
            key = (slug, pr)
            changed = changed_code or changed_outputs
            if changed and key not in MANUAL:
                sys.exit(f"no hand-read cause for {slug} #{pr}")
            for pkg, old, new in net:
                cause, note = ("none", "")
                if changed:
                    cause, note = MANUAL[key].get(pkg, (None, None))
                    if cause is None:
                        sys.exit(f"no hand-read cause for {pkg} in {slug} #{pr}")
                rows.append({
                    "book": slug, "pull_request": pr, "merged": day.isoformat(),
                    "package": pkg, "from_version": old, "to_version": new,
                    "jump": jump(old, new), "moved_together": len(net),
                    "changed_code": "yes" if changed_code else "no",
                    "changed_outputs": "yes" if changed_outputs else "no",
                    "changed_text": "yes" if changed_text else "no",
                    "cause": cause, "note": note,
                })
            stats["merges_with_net_moves"] += 1
            stats["moves_by_count_" + str(len(net))] += 1
            if changed:
                seen_changed[key] = True
    for key in MANUAL:
        if key not in seen_changed:
            sys.exit(f"hand-read entry has no matching update: {key}")
    rows.sort(key=lambda r: (r["merged"], r["book"], r["pull_request"], r["package"]))
    fields = list(rows[0].keys())
    with open(here / "updates.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    releases = {(r["package"], r["to_version"]) for r in rows}
    first = {}  # each release takes the jump of the first row that moved to it, in merge order
    for r in rows:
        first.setdefault((r["package"], r["to_version"]), r["jump"])
    print("releases by jump, first merge that moved each:", dict(Counter(first.values())))
    print("pin moves reaching main:", len(rows))
    print("updates reaching main (merges with a net move):", stats["merges_with_net_moves"])
    print("distinct releases:", len(releases), "packages:", len({r["package"] for r in rows}))
    print("jump:", dict(Counter(r["jump"] for r in rows)))
    print("moves per merge:", {k[len("moves_by_count_"):]: v for k, v in sorted(stats.items()) if k.startswith("moves_by_count_")})
    print("updates (merges whose own diff moves a pin) that changed example code or outputs, on main:", stats["updates_changing_code_or_outputs"])
    print("rows in updates that changed code or outputs:", sum(1 for r in rows if r["changed_code"] == "yes" or r["changed_outputs"] == "yes"))
    print("pull requests whose own diff moves a pin:", pr_diff_prs, "moves in those diffs:", pr_diff_moves)
    print("pin moves in the pull-request diffs that did not reach main:", pr_diff_moves - len(rows))
    for slug, pr, n, ch in zero_net:
        print("  no net pin move, own diff moved", n, "pins:", slug, f"#{pr}", "changed code or outputs:", ch)
    print("pin moves without a pull request number:", stats["pin_moves_without_pr_number"])

    if "--open" in sys.argv:
        write_open(clones, here)


def write_open(clones, here):
    rows = []
    no_moves = 0
    for slug in SLUGS:
        repo = clones / f"book-{slug}"
        refs = git(repo, "ls-remote", "--refs", "origin", "refs/pull/*/merge")
        for line in refs.splitlines():
            n = int(re.search(r"refs/pull/(\d+)/merge", line).group(1))
            local = f"refs/record/open/{n}"
            git(repo, "fetch", "-q", "--no-tags", "origin", f"refs/pull/{n}/merge:{local}")
            parents = git(repo, "rev-list", "--parents", "-n1", local).split()[1:]
            head = parents[1]
            # merged already, so not open: skip
            if subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", head, "origin/main"]).returncode == 0:
                continue
            found = moves(pins(repo, parents[0]), pins(repo, local))
            if not found:
                no_moves += 1
            for pkg, old, new in found:
                rows.append({"book": slug, "pull_request": n, "package": pkg,
                             "from_version": old, "to_version": new})
    rows.sort(key=lambda r: (r["book"], r["pull_request"], r["package"]))
    with open(here / "open.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else
                           ["book", "pull_request", "package", "from_version", "to_version"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("open pull requests with a merge ref and a pin move:", len({(r["book"], r["pull_request"]) for r in rows}))
    print("open pin moves:", len(rows), "open pull requests with merge ref but no pin move:", no_moves)


if __name__ == "__main__":
    main()
