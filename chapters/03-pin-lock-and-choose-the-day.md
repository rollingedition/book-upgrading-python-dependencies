---
chapter_id: pin-lock-and-choose-the-day
---

# Pin, lock and choose the day you resolve

By the end of this chapter you can lock a project to the releases that an index held at a moment you choose, let a second person install from that lock, and move it when you mean to.

Two colleagues install the planner, the script behind a lift company's visit plan, from the same list of names. One does it in November and the other on the last day of December. Both installs finish without an error, and they hold different releases of holidays and python-dateutil. Neither install says so, and the first sign may be two plans that disagree.

[Chapter 1](#the-planner-and-its-pins) avoided this by typing its pins by hand. That was enough for one upgrade on one machine. For a second person, let a tool write the list. A resolver picks the releases, a lock file records them, and a cutoff fixes the moment at which the index is read. We lock two of the planner's five libraries here, holidays and python-dateutil, with whatever they need. We call them the pair. The day changes both, because a rule in one holds back the other. The planner's own lock would list all five.

## Why six pins typed by hand fall short {#why-pins-by-hand-fall-short}

A list typed by hand holds only what its author remembered. The planner imports five libraries, and the package six isn't one of them, so nothing in the planner's code says to list it. python-dateutil 2.9.0.post0 needs six, and python-dateutil 4.0.0 needs tzdata instead. Forget either one, and what happens next depends on which.

The install won't tell you if it takes only the names on the list, as [chapter 1's environments](#build-both-environments) do. Leave out six, and the old environment builds, then the planner stops when python-dateutil tries to import it. That's the better case, because someone sees it. Leave out tzdata, and the new environment builds and the planner runs to the end. It reads the machine's own zone files if there are any. On a machine that has none, it prints local times in the UTC column and exits with code 0, and an engineer is sent out at the wrong hour. Run `uv pip check --python new` before the first plan: it reports either gap.

A list of ranges has another problem, because it leaves the choice to the day. Suppose it reads `holidays>=0.109`. The list doesn't say which holidays that is: it's the newest release that fits when the install runs. Two installs a month apart can build two different planners from it, and both finish without an error.

So a second person needs more than names. They need the exact version of every package, including the ones that nobody thought to list, the files of each version, and the moment at which the choice was made.

## Build a small resolver {#a-small-resolver}

A **resolver** is the part of a package installer that picks one release of each package, so that every version rule stated by the project and by the packages themselves holds at once. It reads those rules in two places: your project's own list, and what each release publishes about the packages it needs. A **direct dependency** is a package that a project lists among its own requirements. A **transitive dependency** is a package that a project doesn't list, and needs only because one of its dependencies requires it. Here the direct ones are holidays and python-dateutil. The transitive ones are six, which python-dateutil 2.9.0.post0 needs, and tzdata, which python-dateutil 4.0.0 needs.

A resolver starts with the newest release of each package, as uv's page on [resolution](https://docs.astral.sh/uv/concepts/resolution/) describes. **Backtracking** is a resolver's way of searching: when a choice breaks a rule, it goes back to an earlier choice and tries another release there. A resolver that backtracks far enough finds a set that fits, or reports that there is none.

To see each step, we use a small resolver of our own, one short function in `examples/lib/lock.py`. uv's is far more elaborate, but it shares the order: the newest release first, then the next one down when a rule rules it out.

Every lock in this chapter is made against a local stand-in for PyPI. It's a small server that holds the releases this book uses, one [wheel](#lock-the-same-set-twice) for each, with PyPI's upload times and the rules that each release publishes. The small resolver reads the same record directly, from `releases.csv`. Here it gets the pair, python-dateutil first, and only the releases uploaded before Nov 20, 2026. The record has no holidays release older than {{out:resolve-by-hand:holidays pin}}. With one of those in it, this search could end elsewhere, as [chapter 8](#move-one-thing-per-step) shows with uv.

[Example: resolve-by-hand](../examples/resolve-by-hand.py)

The newest python-dateutil doesn't survive the next choice. The resolver keeps 4.0.0, then reaches holidays {{out:resolve-by-hand:holidays pin}}, which requires python-dateutil below 3. So it takes 4.0.0 back and tries 3.0.0, which fails on the same rule. After {{out:resolve-by-hand:releases rejected before the fit}} rejected releases, {{out:resolve-by-hand:python-dateutil pin}} fits, and it brings six {{out:resolve-by-hand:six pin}} with it.

Read the rejected lines for the rule that they name. Nothing is wrong with python-dateutil 4.0.0. What holds it back is a line published by another package, and holidays 0.111 has a wider one that accepts it. So with these three holidays releases to choose from, a set with python-dateutil 4.0.0 needs a newer holidays too. (Releases from before the limit would accept it as well, and our small index leaves them out.) One resolve can move both, and [chapter 8](#move-one-thing-per-step) shows how to move them one at a time.

A release can also state which Python it needs, and python-dateutil 4.0.0 does. uv checks that against the range of Python releases that your project allows. The small resolver here leaves it out.

## Lock twice, get the same bytes {#lock-the-same-set-twice}

A **lock file** is a generated file that records the exact version of every package a project needs, transitive dependencies included, usually with a hash of each file. Machines with the same platform and Python version that install from it get the same versions. For each version, uv's lock lists the files that it may be installed from, and they come in two kinds. A **wheel** is a Python package file that's ready to install: an installer unpacks it, with no build step. A **source distribution**, or sdist, is a package file that holds a release's source, which has to be built before it can be installed.

Each file is listed with its hash. A **file hash** is a short fingerprint computed from a file's bytes, which changes when the bytes do. An installer with the expected hash can reject a downloaded file that doesn't match it. uv makes that comparison before it installs anything from the lock.

Start with the moment at which the index is read, because the lock depends on it. Write it into the project's `pyproject.toml`:

```
[tool.uv]
exclude-newer = "2026-11-20T00:00:00Z"
```

That is midnight in UTC at the start of Nov 20, and uv considers only files uploaded before it. The [next section](#choose-a-cutoff-day) says how to choose it. Then lock the project:

```
uv lock
```

uv writes `uv.lock` beside `pyproject.toml`. Commit both. For a single trial, `uv lock --exclude-newer 2026-11-20T00:00:00Z` gives the same pins without an edit, but it isn't a setting: the next plain `uv lock` drops the cutoff from the file.

Does the answer repeat? The next example locks the pair twice, in two new folders with separate caches, and compares the files.

[Example: lock-twice](../examples/lock-twice.py)

The two files are identical, byte for byte, and the fingerprints show it. Try the same on your own project: copy its `pyproject.toml` into an empty folder, run `uv lock` there, and compare the two files. If they differ, something other than the project and the moment is deciding your pins, and that's the first thing to find.

Now the second person. They get the two committed files and run one command:

```
uv sync --locked
```

It makes the project's environment, in `.venv`, and installs the versions that the lock holds. With `--locked` it never resolves again on its own: if someone has added a dependency and not locked, it stops with exit code 1. The second person chooses nothing.

pip can answer the same question, and on this pair it agrees with uv. pip {{version:pip}} has a `pip lock` command, which its help labels experimental. It writes the format that [PEP 751](https://peps.python.org/pep-0751/) defines, not a `uv.lock`. The next example runs it at two cutoffs beside `pip install --dry-run --report`, which reports what pip would install, and `uv pip compile`, which writes pins to a requirements file.

[Example: pip-and-uv-agree](../examples/pip-and-uv-agree.py)

At each cutoff, all {{out:pip-and-uv-agree:tools that agree at each cutoff}} commands name the same pins. That's one pair on one index, not a promise about your project. We recommend `uv lock` for a project that uses uv, and leaving `pip lock` for trials while it's experimental.

## Choose the day you resolve {#choose-a-cutoff-day}

The three commands that end the [previous section](#lock-the-same-set-twice) gave one answer for Nov 20 and another for Dec 31. What changed is what the resolver could see. A **resolution cutoff** is a date and time given to a resolver, which then considers only files uploaded to the package index before it. It lets someone repeat a resolve later without picking up newer releases. Without one, a resolve takes the index as it stands when it runs, as the two colleagues' installs did.

Write the moment out in full, with its time zone. In this book, "the Nov 20 cutoff" is `2026-11-20T00:00:00Z`, the first moment of that day in UTC, so a file uploaded during Nov 20 is already too late. To use a local time, give its offset: `2026-11-20T00:00:00-05:00` is midnight in New York, and uv records it in the lock as 05:00 UTC. Never write the date alone. uv reads `2026-11-20` as the end of that day in the machine's own time zone, so colleagues in New York and Tokyo would lock at moments 14 hours apart. pip reads the same date as the start of the day.

[Example: upload-timeline](../examples/upload-timeline.py)

![Upload times of holidays, python-dateutil and tzdata releases from October to December 2026, with the Nov 20 and Dec 31 cutoffs as vertical lines; only holidays 0.110 and 0.111 fall between the two lines.](../examples/figures/pair-uploads-and-cutoffs.svg "Upload times of the releases that this book uses, with the two cutoffs; other releases aren't drawn")

In {{fig:pair-uploads-and-cutoffs}}, look at what falls between the two lines. Only holidays does: {{out:upload-timeline:holidays releases hidden by the Nov 20 cutoff}} releases, which take the newest one from {{out:upload-timeline:newest holidays at Nov 20 cutoff}} to {{out:upload-timeline:newest holidays at Dec 31 cutoff}}. python-dateutil 4.0.0 and tzdata 2026.6 stand to the left of both lines, so both could be seen on Nov 20. You might expect the two locks to differ by one pin.

[Example: lock-on-two-days](../examples/lock-on-two-days.py)

| Package | Nov 20 pin | Dec 31 pin |
| --- | --- | --- |
| holidays | {{out:lock-on-two-days:holidays, Nov 20 pin}} | {{out:lock-on-two-days:holidays, Dec 31 pin}} |
| python-dateutil | {{out:lock-on-two-days:python-dateutil, Nov 20 pin}} | {{out:lock-on-two-days:python-dateutil, Dec 31 pin}} |
| six | {{out:lock-on-two-days:six, Nov 20 pin}} | {{out:lock-on-two-days:six, Dec 31 pin}} |
| tzdata | {{out:lock-on-two-days:tzdata, Nov 20 pin}} | {{out:lock-on-two-days:tzdata, Dec 31 pin}} |

One package became visible, and {{out:lock-on-two-days:pins that differ}} pins moved. On Nov 20, holidays 0.109 kept python-dateutil below 3. holidays 0.111 accepts 4.0.0, so python-dateutil moves as well, and with it six leaves and tzdata arrives. When a lock moves further than you expected, look for the one release whose rule changed.

A cutoff works on files, not on whole releases. If a release's sdist was uploaded before the cutoff and its wheel after it, uv locks the release with the sdist alone, and the install has to build it. We saw this with a package made up for the test. And a cutoff hides only what was added later. It can't bring back a release that has since been yanked, which is how a project withdraws one: a new resolve at the same cutoff skips it. So keep the lock as well as the moment.

Chapter 1's old pins were chosen by hand, and no cutoff gives them. They hold holidays 0.109 beside phonenumbers 9.0.45, which was uploaded on Dec 4, 2026. holidays 0.110 was uploaded on Dec 1, so any cutoff late enough for that phonenumbers lets in the newer holidays too, and a resolver takes it.

A cutoff has a second use: set a few days back, it keeps you off releases that nobody has tried yet. It holds back security fixes too, and `uv lock --upgrade-package` exits with 0 without telling you. [Chapter 9](#wait-or-take-it-now) weighs that wait against a security fix.

**Working rule:** Write the cutoff into `pyproject.toml` as a full timestamp with its time zone, and commit it with `uv.lock`, whenever someone may have to repeat the resolve. If they only have to install, the lock is enough without it.

## When a fresh lock isn't fresh {#when-a-fresh-lock-isnt-fresh}

December comes, and you want December's pins. You change the date in `pyproject.toml`, run `uv lock`, and it finishes with exit code 0. Has anything moved?

[Example: renew-a-lock](../examples/renew-a-lock.py)

Nothing has. After the edit and a second `uv lock`, `uv sync --locked` still installs {{out:renew-a-lock:installed after a later cutoff and uv lock}}. uv keeps the versions that an existing `uv.lock` holds as long as they fit, as its page on [locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/) says, and in December November's pins still fit every rule. `--locked` doesn't object, because the lock still fits the project. The planner would go on printing November's plan under a December date.

To renew a lock on purpose, change the date and then ask for the upgrade:

```
uv lock --upgrade
uv sync --locked
```

Now the environment holds {{out:renew-a-lock:installed after uv lock --upgrade}}. `uv lock --upgrade` also lists each package that it updated, added or removed. If it lists none, nothing newer fits your rules and your cutoff.

A requirements file has the same trap. `uv pip compile` keeps the pins that its output file already holds:

```
uv pip compile requirements.in -o requirements.txt --exclude-newer 2026-11-20T00:00:00Z
uv pip compile requirements.in -o requirements.txt --exclude-newer 2026-12-31T00:00:00Z
uv pip compile requirements.in -o requirements.txt --exclude-newer 2026-12-31T00:00:00Z --upgrade
```

The first command writes November's pins, the second keeps them, and the third moves them. The next example runs all three, then compiles once more into a new file as a control.

[Example: compile-over-an-old-file](../examples/compile-over-an-old-file.py)

At Dec 31 without `--upgrade`, holidays stays at {{out:compile-over-an-old-file:holidays pin, Dec 31 without --upgrade}}. Into a new file, on the same day and also without the flag, it comes out at {{out:compile-over-an-old-file:holidays pin, Dec 31 into a new file}}. So the old file, and not the cutoff, set the pin.

The opposite surprise is a lock that changes when no pin did. `uv.lock` names the index that each package came from, so two machines that reach the index at different addresses write different files for the same pins. That's why the server in this chapter's examples keeps a fixed port. If your team uses an internal mirror, put its address in `pyproject.toml`, so that everyone locks against the same one.

**Working rule:** Pass `--upgrade` when you mean the pins to move, and read the list of what moved before you commit the lock. Leave it off when you're adding one dependency and want the rest to stay where they are. `--upgrade` moves everything that can move, so when you want to know which package changed what, move them [one at a time](#move-one-thing-per-step) instead.

## What a lock leaves open {#what-a-lock-leaves-open}

Two machines that install from one lock can still differ in three places: the file that each one picks, the zone data that python-dateutil reads, and Python itself.

A version can have several files. Where a release has one wheel for each platform, `uv.lock` lists them all, and a laptop and a server can rightly install different ones. The pair has no such choice to make: each of its wheels is tagged `none-any`, for any platform. The hash then settles whether a file is the one that the lock names. `uv.lock` always holds hashes. A requirements file holds them only if you ask, and you have to ask on both sides:

```
uv pip compile requirements.in -o requirements.txt --generate-hashes --exclude-newer 2026-11-20T00:00:00Z
uv pip install --require-hashes -r requirements.txt
```

Give `--generate-hashes` on every compile, because one without it writes the file without its hashes. The install then rejects any requirement that has no hash, as [pip does](https://pip.pypa.io/en/stable/topics/secure-installs/) in the same mode. How exact is the check? The next example changes one digit of one hash.

[Example: one-wrong-digit](../examples/one-wrong-digit.py)

One wrong digit of 64 is enough. With the hashes as they were, the install passes. With the first digit of the holidays hash changed, uv stops with exit code {{out:one-wrong-digit:exit code, one digit changed}}, names holidays in its "Hash mismatch" error, and installs nothing.

The zone data is harder to pin, because the lock doesn't have the last word on it. python-dateutil looks for a zone in the machine's own files first. Only if they don't have it does 4.0.0 turn to the tzdata package, and 2.9.0.post0 to a copy that it carries inside itself. The [release notes for 3.0.0](https://github.com/dateutil/dateutil/blob/4.0.0/NEWS), which dropped that copy, say so too. So a lock that pins tzdata 2026.6 settles the zone rules only on a machine without zone files. The planner turns every local time into UTC by those rules, and on a machine with older files a visit's UTC time could move with no change to any pin.

Python isn't in the lock either. `uv.lock` records the range of Python releases that the project allows, not the one that is installed. To fix that too, run `uv python pin {{version:python}}` and commit the `.python-version` file that it writes. `uv sync` then uses that release, or stops if it can't find it.

So a shared lock gives two people the same pair, file for file. The plan rests on more than that: three libraries that this small lock leaves out, each machine's zone files, and its Python. When two people hold one lock and their plans still differ, look there before you suspect a package. [Chapter 4](#rerun-the-old-pins-first) begins from the same place, by rerunning pins that nobody has moved.
