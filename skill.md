---
description: Use when upgrading, updating or bumping Python dependencies, when changing pins or a lock file with pip or uv, when reviewing a Dependabot or Renovate pull request, when output changes after an upgrade, when a security advisory names a pinned package, or when checking a coding agent's upgrade patch. Teaches a checked upgrade from the book Upgrading Python Dependencies, by comparing old and new output, reading each changed line, tracing it to its package, guarding it with snapshots and property tests, moving dependent packages in order, taking security fixes against a cutoff, gating what merges, and checking an agent's patch. Not for building or publishing a package.
---

Rules for every procedure:

- Keep the old environment beside the new, and leave the old one alone until both runs are saved.
- Stop and ask a person, with the evidence, before you accept a changed output, lift a cap or override a pin, merge over a hold, or write an expected output or test you will be judged by.
- Never merge or push; report the verdict. Never run a patch's code where credentials can be reached.

## Upgrade one project and compare old with new

Use when an upgrade could change output that a person or a system relies on.

1. Write the old pins to `old-pins.txt` and the new pins to `new-pins.txt`, listing every transitive package. ([Build the old environment beside the new](#build-both-environments)) With a `uv.lock`, make two copies of the project instead, alike but for the old and the new `pyproject.toml` and `uv.lock`; run `uv sync --locked` in each, and go to step 3. ([Lock twice](#lock-the-same-set-twice))
2. Create two environments: `uv venv old` and `uv pip install --python old -r old-pins.txt`. Repeat with `new`. Run `uv pip check --python old`, and the same for `new`: a set with a missing package still builds.
3. If a run sends, charges or overwrites anything, run only the part that computes, or stop and ask. Run the project's own script on the same input with each environment's Python. On Linux and macOS: `old/bin/python your_script.py`. On Windows PowerShell: `old\Scripts\python.exe your_script.py`. In a project copy, use its `.venv` as the environment. Save both outputs with the pins and the input. ([Run the same sites through both](#same-sites-two-plans), [the example](examples/upgrade-and-compare.py), [Keep the old plan](#keep-what-the-run-used))
4. Pair lines by a key the upgrade cannot change, not by position.
5. Propose a verdict for each changed line, from the project's rules and the person who relies on it, before you open the library's notes. Stop and ask that person before you accept one. ([Read every changed line](#read-every-changed-line))
6. Write a five-line decision: verdict, what improves, what must be corrected by hand, and what a person must answer. Unless a named person can correct every wrong line before the output is used, write "hold". ([Decide, in five lines](#decide-in-five-lines))

Check: the pairs match, and each changed line has a verdict. Exit code 0 does not mean the output is right.

## Read a version number and a changelog

Use when deciding how much to read before taking a release, or before trusting a changelog.

1. Compare the output on every update, patches included, unless the package's results reach nothing you print, store or send. The size of the jump sets how long you read notes, not whether you check. ([Check "patches are safe"](#check-the-usual-advice))
2. For each changelog line that names something you use, run that case on both versions, with an ordinary case beside it. A fixed value is a different result for everyone who had the old one. ([Read the notes against the behaviour](#read-notes-against-behaviour), [the example](examples/notes-against-behaviour.py))
3. Where the notes are silent on something you cannot afford to get wrong, test it anyway.
4. Write "changed after the upgrade" unless you moved that package alone. ([Tell changed files from changed behaviour](#changed-files-or-changed-behaviour))

Pitfall: keep printed library versions out of the output you compare.

## Pin, lock and choose the resolution cutoff

Use when setting up pins, a `uv.lock` or a requirements file, or when a second person must install the same versions.

1. Write a cutoff into `pyproject.toml` as a full timestamp with its time zone, such as `exclude-newer = "YYYY-MM-DDTHH:MM:SSZ"`. It decides which uploads the resolver can see. ([Choose the day you resolve](#choose-a-cutoff-day))
2. Run `uv lock`, then commit `pyproject.toml` and `uv.lock` together.
3. Install with `uv sync --locked`. It stops with exit code 1 when the lock does not match the project.
4. To move pins on purpose, change the cutoff, run `uv lock --upgrade`, and read the list of what moved. A plain `uv lock` keeps existing pins. ([When a fresh lock isn't fresh](#when-a-fresh-lock-isnt-fresh))
5. For a requirements file, compile with hashes each time: `uv pip compile requirements.in -o requirements.txt --generate-hashes --exclude-newer YYYY-MM-DDTHH:MM:SSZ`. Add `--upgrade` to move pins. Install with `uv pip install --require-hashes -r requirements.txt`. ([What a lock leaves open](#what-a-lock-leaves-open))
6. Pin the Python with `uv python pin {{version:python}}`, and commit the file it writes.

Pitfall: a cutoff applies to files, so a release can be locked without its wheel and then need building. A cutoff also holds back security fixes.

## Trace each changed line to the package that caused it

Use when several packages moved and you need the one that changed a given line.

1. Run the known-good set under two hash seeds. On Linux and macOS: `PYTHONHASHSEED=0 python your_script.py > seed0.txt`. On Windows PowerShell: `$env:PYTHONHASHSEED = "0"; python your_script.py > seed0.txt`, which stays set until you change it. Repeat with `1` and `seed1.txt`, with the old environment's Python in place of `python`. If the two differ, or differ from the output you kept, explain those lines first. ([Rerun the old pins first](#rerun-the-old-pins-first), [the example](examples/run-the-old-set-twice.py))
2. Start every move from the known-good pins. Copy `old-pins.txt` to `one-move.txt`, change one pin, build an environment from the whole file, and compare its output under seed 0 with `seed0.txt`. With a `uv.lock`, move the one package in a fresh copy of the old project instead: `uv lock --upgrade-package "NAME==VERSION"`. ([Move one package at a time](#move-one-package-at-a-time))
3. Name a cause only when one move alone reproduces the changed line exactly as the new pins print it.
4. When a rule stops a package moving alone, choose a reference that already holds the step you need. Name it, and check it does not already contain the changed line. ([When a package can't move alone](#when-a-package-cant-move-alone))
5. When a package had several releases between the pins, bisect them to the first that changes the line. This works only if the change stays once it appears. ([Find the first release that changes the line](#find-the-first-release))
6. If one move changes only part of a line, look for a second package. If no single move changes it, start from the new pins and put one package back at a time. Write "untraced", with the moves you tried, only when that fails. ([When two packages change one line](#when-two-packages-change-one-line))

## Catch the next silent change with a snapshot and a property

Use when tests pass but a plain run shows a change, or when the next such change must fail.

1. Run the old pins, read the output, and store all of it that people use, without values that vary between runs: times, absolute paths, random IDs, unordered results. Compare later runs with it using snapshot testing; the book uses syrupy. ([Store the plan as a snapshot](#store-the-plan-as-a-snapshot), [the example](examples/snapshot-with-syrupy.py))
2. When a snapshot fails, read the full diff with `python -m pytest -vv`, and propose a verdict for each changed line. Stop there and leave the test failing: run `--snapshot-update` only after the person who uses the output has accepted every line, and never in CI. ([Review a snapshot change before accepting it](#review-a-snapshot-change))
3. For each rule that must hold for every input, write a property test that generates inputs. Where the input space is small, try all of it. If the rule allows a rejection, also test inputs that must be accepted. See each property fail once on something wrong. ([State a rule that holds for every input](#state-a-rule-for-every-input))
4. Take the rule's right answer from outside the library under test, such as a holiday list kept in your project.

## Compare the interfaces, and turn the warnings into errors

Use when a release may have removed or changed a public name, or a dependency warns about a change.

1. Compare public names and signatures without running either release. Install griffe. Put each release in its own folder: `uv pip install --no-deps --target api-old "NAME==OLD"`, and the same with `api-new` and the new version. Load each with `griffe.load("IMPORT_NAME", search_paths=["api-old"])`, and list `griffe.find_breaking_changes(old, new)`. ([Diff two interfaces without running them](#diff-two-interfaces), [the example](examples/griffe-on-every-pair.py))
2. Treat the list as a search list. For each removed name, search your code for its callers, and try the name in the new release before you call it gone. ([What an interface diff misses](#what-an-interface-diff-misses))
3. Remember what a diff cannot see: a changed value, an accepted argument, a return type, or a default set outside the signature.
4. Make warnings errors for your own modules. In `pyproject.toml`, under `[tool.pytest.ini_options]`, set `filterwarnings = ["error::DeprecationWarning:your_module"]`, and import each of your modules in a test. Add a `FutureWarning` line where you use one. ([Turn warnings into errors in tests](#turn-warnings-into-errors))
5. Run `python -m pytest`, and read dependencies' warnings in its summary. `-W error::DeprecationWarning` would fail the run on a dependency's own warning.

Check: a deliberate warning in a test fails it.

## Measure how far the numbers move, and whether it matters

Use when a model or scorer changes after an upgrade and no single value is what to check.

1. Fit both releases on one machine, with the same data and training seed. Count the decisions that people act on, not every score, and report how many changed. ([Count the decisions that changed](#count-changed-decisions), [the example](examples/same-model-two-releases.py))
2. Compare the saved settings of both releases. Where a value differs, force it on the old release. If the scores then match, that setting is the cause. ([Prove that the new default did it](#prove-the-default-did-it))
3. Put the old setting back on the new release. If the old result does not return, the library's code changed too; bisect its releases. ([Try the way back](#try-the-way-back))
4. Measure the seed spread: refit the old release with several training seeds and count changed decisions. Compare the upgrade's change with that spread. ([Compare the move with a new seed's](#compare-with-a-new-seed))
5. To steady the decisions, propose averaging the scores over several training seeds. Stop and ask before you choose it or the release. Then store the averaged result beside the number of decisions by which two such results differ. ([Decide what the move means](#decide-what-the-move-means))

Pitfall: a changed decision is not a regression by itself. Use a tolerance only where people act on the score, and they can say what difference matters.

## Move updates that depend on each other

Use when an update does not move, or when several packages must move together.

1. After `uv lock --upgrade-package NAME`, find an `Updated` line for NAME. If there is none, run `uv tree --outdated --frozen`; a package with no `latest` beside it has nothing newer inside your cutoff. ([When an update succeeds and does nothing](#when-an-update-does-nothing), [the example](examples/asked-but-not-moved.py))
2. Check `pyproject.toml` for a cap or exact pin on the package, and for the cutoff.
3. Find the locked packages that require the stuck one: `uv tree --invert --package NAME --frozen --universal`. ([Read who requires whom](#who-requires-whom))
4. Test a suspect with a dry run that holds it: `uv lock --dry-run --upgrade-package "NAME==VERSION" --upgrade-package "OTHER==VERSION"`. The reason it prints names the rule in the way. If it succeeds, test the next suspect. Stop and ask before you drop a cap, or override a rule with `override-dependencies`. ([Find the rule in the way](#find-the-rule-in-the-way))
5. Before you name a version, give each linked package a floor at its present pin (`NAME>=VERSION`), so that none goes backward. Order the moves so each changes one library. After each, read every `Updated` and `Removed` line, run `uv sync --locked`, and compare the output. ([Choose steps that each move one thing](#move-one-thing-per-step))
6. Group updates only where a rule ties packages together, such as one family. ([Group what has to move together](#group-what-moves-together))

Check: `uv.lock` holds the requested pin, and no other pin went backward.

## Take a security update, and check what you take

Use when an advisory names a pinned package, an audit reports a vulnerability, or a bot opens a security pull request.

1. Audit what is installed, not only the lock. On Linux and macOS: `uvx pip-audit@{{version:pip-audit}} --path .venv/lib/pythonX.Y/site-packages -f json`, with your Python's version for `X.Y`. On Windows the folder is `.venv\Lib\site-packages`. An empty `dependencies` list means the path is wrong. Without `--path`, pip-audit reads its own environment. Exit code 1 can also mean that it could not reach its service. ([Why a clean audit means little](#when-a-clean-audit-means-little), [the example](examples/audit-what-is-installed.py))
2. Keep three facts with every audit: the packages it read, the database, and the day. ([Match the pins to published advisories](#match-pins-to-advisories))
3. Compare two tools by advisory identifier and alias, not by row count. `uv audit` is experimental at {{version:uv}}. ([Why two audits print 4 and 8](#why-two-audits-disagree))
4. Find the smallest fix: the first final release above the pin that no advisory covers, that was not yanked and that supports your Python. Read every record for the package, since two can name different fixes. ([Take the smallest version that fixes it](#take-the-smallest-fix))
5. Move one package per command, `uv lock --upgrade-package "NAME==VERSION"`, then run `uv sync --locked` and compare the output. Audit again, with step 1's command and `uv audit --frozen --preview-features audit-command`.
6. Version updates wait three days; security updates do not. If a fix is newer than the cutoff, write two things in `pyproject.toml`: the requirement `NAME>=VERSION`, even for an indirect package, and `exclude-newer-package = { NAME = "YYYY-MM-DDTHH:MM:SSZ" }` beside the cutoff. Delete the exemption once the main cutoff passes its date. ([Wait three days, or take it now](#wait-or-take-it-now))

Stop and ask before you keep a pin with a published vulnerability, or take a fix that changes behaviour you rely on.

## Decide what merges, and roll out in stages

Use when a bot or a person decides whether an update may merge, or when a new version will run on real input.

1. Write the gate as conditions checked in order; the first true one gives the verdict. Hold when no pin moved, evidence is missing, a version update is under three days old (a security update skips this condition and no other), a changed line has no traced cause, a new pin has a known advisory, or a test or warning fails. Mark for a look when a change is traced or a decision changed. Report "eligible" only when tests ran and passed and the stored output is unchanged. ([Write the rule down as a gate](#write-the-gate), [the example](examples/gate-an-update.py))
2. Test the gate by breaking a known-good update in each way it should catch; every break must stop.
3. When a release disagrees with the official source that the project follows, propose a file of exceptions that the program reads, with the source of each row and the person who keeps it. Without a source, stop and ask. ([Give the planner the company's dates](#set-the-companys-dates))
4. Before each rollout step, run that day's real input through both versions. Nothing may act on the new version's output. Hold the step when the new version stops on a row, or a line differs with no trace. ([Run old and new side by side](#run-old-and-new-side-by-side))
5. Stop and ask before each step goes live. Switch one group at a time, such as one region, and check it before the next. If both write to one store, first check that the old version can read the new one's rows. ([Switch one country first](#switch-one-country-first))
6. Before a step, list what the changed lines will send, trigger or load, and who corrects each. A rollback restores lines but cannot unsend. ([Go back, and see what stays](#go-back-and-see-what-stays))

Stop and ask when a verdict is "look", and before a hold is lifted.

## Hand the fix to a coding agent, and check its patch

Use when an agent will write a fix for changed behaviour, or when you review an agent's upgrade patch.

1. Before you ask for a patch, write a failing test that holds the owner's answer as a rule, with at least one case beyond the one that raised the question. If you will write the fix, stop and have the owner read the test first. Record the owner's words and the files the patch may change. If you cannot write the test, go back to the owner. ([Pack the evidence](#pack-the-evidence), [the example](examples/evidence-pack.py))
2. Copy only the files that the task allows into a fresh copy of the project, and read them before you run anything. Run them only in a container that holds no credentials; without one, stop and ask. Refuse the patch if it changes any other file, the owner's test fails on either set of pins, another output line changes on the same pins, or one of the project's tests fails. ([Three patches](#three-patches-for-one-line)) ([Send bad patches through the checks](#send-bad-patches))
3. Refuse a patch that changes the code, the test and the pins together. A changed test goes first, as its own change, read by its owner.
4. Test the cause the patch claims, on the code without the patch: move the named package forward on the old pins and back on the new, alone. If that cannot run, write "claimed, not tested" beside the cause in the merge note. ([Test the cause that a patch claims](#test-the-claimed-cause))
5. Leave to a person what no check can decide, such as whether the owner's answer is right. ([What a person still decides](#what-a-person-still-decides))

Passing every check means "read the diff", never "merge".
