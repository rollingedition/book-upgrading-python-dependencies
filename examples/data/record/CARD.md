# Data card: the update record

Licence: CC BY 4.0. Attribution: Rolling Edition, *Upgrading Python Dependencies* (2026).

## What a row is

`updates.csv` has one row per **pin move that reached `main`**: one package whose pinned version in a book's `examples/requirements.txt` changed from one version to another in a merged pull request, between 21 October and 31 December 2026 (UTC).

- 579 rows, from 466 merged pull requests (the "updates"), across 17 public book repositories.
- `open.csv` lists the pin moves of pull requests that still had a merge ref when the script ran (a snapshot; see Limits).

## The rule for an update

An **update** is a merge commit on a book's `main` branch whose net change to `examples/requirements.txt` moves at least one package from one pinned version to another. Concretely, for each merge commit M with first parent P:

- A **pin move** is a package pinned (`name==version`) in both P and M with a different version. Names are normalised (lower case, `-_.` treated alike).
- A package that is only added, or only removed, is **not** a pin move. A person adding a library is therefore never an update.
- A move that is already on `main` through another merge gives a zero net change and produces no row. Such pull requests still show moves in their own diff: 2 pull requests (#49 in observability, #44 in time series) show no net move at all.
- Every pin move reached `main` through a merge commit. Direct commits to `main` that move a pin: none in the window.

Most updates are Renovate's (413 merges from `renovate/*` branches). The other 53 come from our own `fix/` and `agent/` branches that moved a pin as part of an update or a fix. The rule does not depend on the branch name; a branch that moves no pin is not an update.

## Window

Merge commits whose committer time falls between 2026-10-21 00:00 and 2026-12-31 23:59:59 UTC. This is ten weeks.

## How it was made

1. Clone the 17 public repositories with `git clone --filter=blob:none` (no token, no GitHub API).
2. Walk `origin/main` first-parent, merges only, inside the window.
3. Read `examples/requirements.txt` at the merge and at its first parent; compare pins as above.
4. Pull request number: from the merge subject (`Merge pull request #N from ...`).
5. Changed files: `git diff --name-only` between the merge and its first parent (net change to `main`).
   - `changed_code`: a path matching `examples/**/*.py`.
   - `changed_outputs`: a path matching `examples/**/*.out`, `examples/figures/`, or `examples/data/recorded/`.
   - `changed_text`: a path under `chapters/` or `narration/`, or `README.md`, `skill.md`, `concepts.toml`.
   - Other paths (`.github/`, `examples/requirements.in`, `examples/vendor/`) set no flag. `examples/requirements.txt` and `.python-version` are the pins themselves.
6. `cause` and `note` for the 16 updates that changed code or outputs were read by hand from each diff and its commit message. The reading is in the script (`MANUAL`), so a regenerated file keeps it. The 16 are the 15 updates that have rows plus time series #44, which has no rows: its three pin moves were all repeats of moves already on `main`, and its code, output and text changes are ours.

## Fields

| field | meaning |
|---|---|
| `book` | repository slug, `book-` prefix removed |
| `pull_request` | the merged pull request number in that repository |
| `merged` | UTC date of the merge commit |
| `package` | normalised package name |
| `from_version`, `to_version` | pinned versions before and after, as written in the file |
| `jump` | `major`, `minor`, `patch` or `other` (below) |
| `moved_together` | how many pin moves the same merge made (including this one) |
| `changed_code` | `yes` if the merge changed an example's `.py` file |
| `changed_outputs` | `yes` if it changed a recorded output (`.out`, figure, or recording) |
| `changed_text` | `yes` if it changed book text (chapters, narration, README, skill, concepts) |
| `cause` | `library`, `ours`, `version line only`, `unclear`, or `none` (below) |
| `note` | one line, only for updates that changed code or outputs |

**jump.** Take the first three release numbers of each version (the leading `N.N.N` part, padded with zeros, ignoring epochs, pre-, post-, dev and local suffixes). The jump is the first of major, minor, patch whose number differs. `other` is used when a version has no numeric release part, or when the first three numbers are equal (only a suffix or a fourth number differs, as with `0.110.dev…` to `0.110`, or `0.66b2` to `0.66b3`). Direction (up or down) is not recorded. For calendar-style versions (for example `2026.6`) the rule reads a change of the second number as `minor`.

**cause.** Only for the updates that changed code or outputs. It answers "what does the diff show caused the changed example?", package by package:
- `library`: the diff or the commit ties the changed example to this package's behaviour (for example a changed error code, a removed import path, a new recognizer, a changed printed version).
- `ours`: the change is our own, and the diff does not tie it to any version change.
- `version line only`: the only changed output line prints this package's version.
- `unclear`: the update changed an example, but the diff and commit do not tie that change to this package (typically a package moved with the one that caused it).
- `none`: no example code or output changed in this update.

Causes are a reading of the diff and its commit message, not a rerun. A `library` cause means the diff or commit ties the change to that package's behaviour; release notes were not read, and no older version was run.

## Limits

- **Ten weeks.** The record starts on 21 October 2026. Anything earlier is not in it.
- **Our own books.** Seventeen repositories, not a sample of the market. Their topics are mostly AI, data and LLM tooling, so the packages are mostly those libraries.
- **Only `examples/requirements.txt`.** Renovate pins that file and `.python-version`. `examples/requirements.in`, `recordings/requirements*.txt` and `prep/` files are not read. Packages that a book pins only in another file are absent.
- **Pins, not runs.** A row says a version changed in a file. It says nothing about whether any output changed except through the flags, and the flags are about the same merge, not about a rerun.
- **Repeats are not counted twice.** Where two pull requests move the same package to the same version, only the one that changed `main` has the row. The other pull request's moves are not rows.
- **`cause` is hand-read** for 16 updates and was not rerun. `none` does not mean "nothing changed": it means no example code or output changed in that update.
- **Versions are strings.** No attempt is made to check that a version exists on PyPI.
- **No labels, no opening times, no bodies or titles, no authors.** Those come from GitHub's API, which this record does not use. Labels in particular (for example `breaking`) are not recorded, so "blocked" updates cannot be identified from the record.
- **Open updates are a snapshot.** `open.csv` lists pull requests that had a `refs/pull/N/merge` ref when the script ran. GitHub keeps that ref while a pull request is open and mergeable. An open pull request that conflicts with `main` has no such ref and is not listed. The list changes as pull requests merge.
- **Calendar-style and pre-release versions** are classified by the rule above, so a `dev` build sequence appears as `other`. The holidays dev builds in time series are 18 of the 25 `other` rows.

## People

No person is in this data. The script reads no author, committer or user fields and writes none. Bot and branch names are not written to the CSV; the pull request number and the book slug identify each update. Pull request titles and bodies, which quote other projects' release notes, are not included.

## How to regenerate

```sh
mkdir clones && cd clones
for s in agent-harnesses business-intelligence-with-agents causal-inference-for-data-scientists \
  context-engineering data-governance-as-code document-parsing-and-extraction \
  evaluating-llm-applications experimentation-and-ab-testing language-models-from-the-ground-up \
  machine-learning-with-tabular-data model-context-protocol-in-practice \
  observability-for-llm-applications open-table-formats primer-on-search-relevance \
  securing-llm-applications-and-agents small-open-models time-series-forecasting; do
  git clone --filter=blob:none https://github.com/rollingedition/book-$s.git book-$s
done
cd ..
python3 maintain/make_record.py clones --open
```

`maintain/make_record.py` (outside `examples/`, so no example touches GitHub) takes the folder of clones as its argument, uses only git and the standard library, never calls GitHub's API, and prints counts (no paths). `updates.csv` depends only on the history of `main`, so it regenerates the same bytes from the same history. `open.csv` depends on GitHub's state when run, so it is a snapshot. The hand-read causes are in the script and must be kept in step with any new updates; the script stops if an example-changing update has no reading.
