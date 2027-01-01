# Data card: the frozen index tables

Licence of these two tables: CC BY 4.0. Attribution: Rolling Edition, *Upgrading Python Dependencies* (2026).
The facts in them (upload times, dependency lines, file hashes) are PyPI's public index as read on 2026-12-31.

Built by `maintain/build_data.py` from pypi.org's public project pages and the wheels in `examples/data/wheels/`.
The script stops if a wheel's SHA-256 differs from the hash PyPI lists for that filename, so each row describes a file
PyPI published unchanged.

## `releases.csv`: the frozen wheels (18 rows, 6,040 bytes)

One row per wheel in `examples/data/wheels/`, the files the examples install and the server serves.

| Column | Meaning |
| --- | --- |
| `package` | normalised name (lower case, hyphens) |
| `version` | the version as PyPI spells it |
| `filename` | the wheel's filename, as PyPI lists it |
| `upload_time` | PyPI's upload time for that file (UTC, ISO 8601) |
| `requires_python` | the Requires-Python line, empty when none |
| `requires_dist` | the Requires-Dist lines from the wheel's own METADATA, as a JSON list (extras and markers as written) |

Packages: cachetools, holidays, phonenumbers, python-dateutil, six, sqlglot, tzdata, xgboost-cpu. The rows are the
releases the chapters use: all 18 frozen wheels and no others. Upload times run from 2024-03-01 (python-dateutil
2.9.0.post0) to 2026-12-21 (xgboost-cpu 3.5.0).

## `release_times.csv`: every release of idna and pygments (114 rows, 4,590 bytes)

Every release of the two packages chapter 9 replays: idna (44 releases) and pygments (70 releases, two of them
pre-releases). A release's time is the earliest upload of its wheels and source distributions. Eggs and installers
are left out, since neither pip nor uv would install them. The period covered is the whole of each package's PyPI
history as read on 2026-12-31: idna from 2013-07-16 to 2026-12-10, pygments from 2006-10-30 to 2026-12-22.

Columns: `package`, `version`, `upload_time`.

Chapter 9's counts use final releases only (no pre-release, no development build). Its "smallest fix" answers ignore
pre-releases too; with them included, the answers are the same (idna 3.15 and pygments 2.20.0, checked on 2026-12-31).

## Limits

- `releases.csv` is not the whole index of these packages: it holds only the releases the chapters use. Any count of
  releases drawn from it is a count of chosen versions, not of releases, and must not be used for a replay.
- The replay in chapter 9 reads `release_times.csv` only.
- Upload times are PyPI's, not the time of any build or test.
