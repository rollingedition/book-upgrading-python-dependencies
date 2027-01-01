---
chapter_id: compare-interfaces-and-read-warnings
---

# Compare the interfaces, and turn the warnings into errors

On the new pins, `import holiday_check` fails. The helper is a small script beside the planner that counts a region's public holidays in a year, and it stops at its decorator with `{{out:warnings-as-errors:heard, cachetools 8.0.0, imported by another module, default}}`. The planner, which gives a lift company's engineers their visits, never imports it. So the plan shows nothing: moved alone, cachetools 8.0.0 [changes no line](#move-one-package-at-a-time), and [the snapshot](#store-the-plan-as-a-snapshot) passes. The next person at the company who needs the helper is the one who finds out.

Two checks could have told us before the upgrade, and this chapter builds both. One compares what each release offers, read from its files, without running either. The other makes a deprecated call fail your tests while it still works. Then we set both beside the checks from the earlier chapters, to see which kinds of change each one misses.

## Diff two interfaces without running them {#diff-two-interfaces}

What did cachetools 8.0.0 take away? The answer is in the release's files, and nothing has to be installed or run to read it. A **public interface** is the set of names in a package, with their signatures, that its maintainers offer for others to use. Anything outside it is internal, and may change without notice. By convention, a name is public when it doesn't start with an underscore, and a signature is the list of parameters that a function takes. An **interface diff** is a list of what was added, removed or changed between the public interfaces of two releases of a package.

Python's `ast` module turns source text into a tree of statements, which is enough to build a small one by hand. This one reads the functions and classes at the top level of each file, the methods of each class, the parameters that can be passed by position, and each class's bases. It also keeps three special methods that callers reach without typing their names, such as `__copy__`, which `copy.copy` looks for.

[Example: signatures-by-hand](../examples/signatures-by-hand.py)

cachetools 8.0.0 lacks {{out:signatures-by-hand:removed}} of the {{out:signatures-by-hand:public names, cachetools 7.3.3}} public names that 7.3.3 has, and adds {{out:signatures-by-hand:added}}. All but one of the missing names are `__copy__`, on the base class and on the caches built from it. The other is `LFUCache.__setstate__`, which `pickle` and `copy.deepcopy` use.

It's tempting to read that list as calls that no longer work, and to search your code for them. The search would find nothing, because nobody types `cache.__copy__()`. The code to look for is `copy.copy` on a cache, or `pickle` and `copy.deepcopy` on an `LFUCache`. And `copy.copy` still works, in its way:

[Example: copy-a-cache](../examples/copy-a-cache.py)

The code adds a second city to the copy, and never touches the original. On 7.3.3 the original still holds {{out:copy-a-cache:items in the original, cachetools 7.3.3}} item. On 8.0.0 it holds {{out:copy-a-cache:items in the original, cachetools 8.0.0}} and counts {{out:copy-a-cache:items that the original counts, cachetools 8.0.0}}, because the two caches share their items while each keeps its own count. A program that copies a cache to try something out would change the original too, and no error would say so. A removed name is a place to look, not always a call that fails.

8.0.0 didn't take the `__copy__` methods out. [PyPI's dates](https://pypi.org/project/cachetools/#history) explain why it lacks them: 8.0.0 came out on Nov 7, 2026, and the methods first appear five days later, in 7.3.1. The higher number is the older release, so it lacks a repair that the old pin has. 8.0.1, from Nov 17, has it too, so a project that copies its caches should move to that release and skip 8.0.0.

The change that stops the helper isn't in the diff at all. It's in how the helper turns the cache off:

```python
@cached(cache=None)
def holidays_uncached(country: str, subdiv: str, year: int) -> frozenset:
```

`cachetools.cached` takes the same parameters in both releases. What 8.0.0 dropped is one value of one parameter, `None` for `cache`, and a signature says which parameters there are, not which values they accept.

## What an interface diff misses {#what-an-interface-diff-misses}

Bazaar's visit is the changed line that hurts the company: [an engineer is sent on a public holiday](#read-every-changed-line). Would an interface diff of holidays have warned us? For a package of that size we use griffe, which reads a release's files as our code did and compares more: default values, keyword-only parameters, and what kind of object each name is. It calls each change that it reports a breakage.

To run it on a package of your own, install griffe, then put the two releases in two folders:

```bash
uv pip install --no-deps --target old cachetools==7.3.3
uv pip install --no-deps --target new cachetools==8.0.0
```

```python
import griffe

old = griffe.load("cachetools", search_paths=["old"])
new = griffe.load("cachetools", search_paths=["new"])
for breakage in griffe.find_breaking_changes(old, new):
    print(f"{breakage.obj.path}: {breakage.kind.value}")
```

That prints the names that our own diff found missing. The book's example makes the same comparison for eight pairs of releases, and counts the plan's changed lines wherever the planner can run with that package moved alone.

[Example: griffe-on-every-pair](../examples/griffe-on-every-pair.py)

The holidays pair has {{out:griffe-on-every-pair:holidays 0.109 to 0.111}}, far more than any other, and nearly all of them say that a public object was removed. The first is `holidays.ABW`. Before you believe a list like that, try its names in the new release:

[Example: removed-names-tried](../examples/removed-names-tried.py)

Of the {{out:removed-names-tried:reported as removed}} objects reported as removed, {{out:removed-names-tried:still there when 0.111 runs}} are still there when 0.111 runs, `holidays.ABW` among them. Only {{out:removed-names-tried:gone when 0.111 runs}} are gone. The rest are on the list because of how 0.111 writes its imports. Its `countries` and `financial` packages keep them under `if TYPE_CHECKING:`, a block that type checkers read and a running program skips, and load each name when a program first uses it. griffe doesn't follow imports in that block. Change the condition to `if True:` in a copy of 0.111, and the whole list shrinks to {{out:removed-names-tried:breakages, with the imports in plain view}} breakages. "Removed" means that griffe didn't find the name in the source, and a package can move a name out of griffe's sight without taking it from anyone.

So the long list is mostly about how the package is written, and neither the long list nor the short one mentions Mar 22. It couldn't. Four kinds of change are outside what this comparison reads:

- **A value.** The date of a holiday is data inside the package. No name or parameter changes with it.
- **An accepted argument.** `cache=None` stopped working under a signature that stayed the same.
- **A return type.** griffe's [guide](https://github.com/mkdocstrings/griffe/blob/2.5.0/docs/guide/users/checking.md) lists it as not yet supported.
- **A default set outside the signature.** XGBoost 3.5.0 has one, set in its compiled code, and [chapter 7](#prove-the-default-did-it) shows how far it moves a model.

{{fig:griffe-count-against-changed-lines}} shows how little the length of the list says about the plan. It has the four packages that the planner can move alone.

![The pair with by far the most breakages changed one line of the plan, and the pair with the fewest changed two](../examples/figures/griffe-count-against-changed-lines.svg "Breakages that griffe reports for four pairs of releases, against the plan's changed lines")

phonenumbers has the shortest list, {{out:griffe-on-every-pair:phonenumbers 9.0.45 to 9.0.46}}, and the most changed lines, {{out:griffe-on-every-pair:phonenumbers 9.0.45 to 9.0.46, changed lines in the plan, of 15}}. sqlglot and cachetools have {{out:griffe-on-every-pair:cachetools 7.3.3 to 8.0.0}} each, and only sqlglot changes a line. The other pairs aren't drawn: holidays 0.109 doesn't accept the newer python-dateutil releases, and the planner doesn't use XGBoost.

**Working rule:** Use an interface diff to find out where to look: search your code for what reaches each name, and try the name in the new release before you call it gone. Don't read a short list, or an empty one, as permission to skip the run.

## Who hears a deprecation warning {#who-hears-a-warning}

The diff has nothing to say about `cache=None`, but cachetools itself did. cachetools 7.3.3, the release that the old pins hold, warns that the form is deprecated each time the helper loads, and 8.0.0 stops accepting it. A **deprecation warning** is a message, raised when code uses a feature that still works, to say that the feature is discouraged and likely to be removed in a later release. So why did nobody at the company see one?

[Example: warnings-as-errors](../examples/warnings-as-errors.py)

It depends on how the helper starts. Run as a script on 7.3.3, it prints `{{out:warnings-as-errors:heard, cachetools 7.3.3, as a script, default}}`. Imported by another module, it prints nothing, and both runs end with exit code {{out:warnings-as-errors:exit code, cachetools 7.3.3, imported by another module, default}}. A helper is there to be imported, so the silent case is the usual one.

Python hides the warning on purpose. By default it shows a `DeprecationWarning` only "when triggered directly by code in `__main__`", as [its documentation](https://docs.python.org/3.13/library/warnings.html) puts it, and ignores the rest, so that people who use a program aren't bothered with messages for its developers. A script's own code is `__main__`. The same code, imported, is the module `holiday_check`.

The warning counts as the helper's because cachetools says so. It raises the warning in its own file, and passes a `stacklevel` that attributes it to the line that called for the decorator. That matters in the next section, where we filter by module: a library that leaves `stacklevel` out has its warnings attributed to itself.

On 8.0.0 there's no warning left to miss. The helper stops with the `TypeError` both ways, and the exit code is {{out:warnings-as-errors:exit code, cachetools 8.0.0, imported by another module, default}}. Not every removal is announced like this one, either. When a library gives no warning, what's left before the upgrade is its release notes and the interface diff, and then a run on the new release.

## Turn warnings into errors in tests {#turn-warnings-into-errors}

To hear the next warning, make it stop the run. In plain Python, the option goes before the script's name:

```bash
python -W error::DeprecationWarning your_script.py
```

With it, the import that was silent on 7.3.3 ends with exit code {{out:warnings-as-errors:exit code, cachetools 7.3.3, imported by another module, warnings as errors}}, and the traceback leads to the decorator's line. That's the gain: the failure comes on the old pins, while the call still works and there's time to replace it. On 8.0.0 the option adds nothing.

Tests are the place to keep it, and pytest takes the same option: `python -m pytest -W error::DeprecationWarning`. pytest already lists the warnings that a plain import hides, in a summary under a passing run, but nobody has to read a summary when the run has passed. Turning them into errors has one drawback. The option applies to every module, and sooner or later a dependency will call something deprecated in its own code. Then the whole run is red over a line that you can't edit, and if you drop the option, your own warnings go with it.

So name your own modules. In `pyproject.toml`:

```toml
[tool.pytest.ini_options]
filterwarnings = ["error::DeprecationWarning:holiday_check"]
```

The last part is the module that the warning is attributed to. Here we try that setting and two other places for the same filter, with one test that imports the helper.

[Example: filter-by-module](../examples/filter-by-module.py)

The setting stops the run, with exit code {{out:filter-by-module:exit code, setting in pyproject.toml}}, and so does `-W error::DeprecationWarning:holiday_check` on pytest's command line. A call to `warnings.filterwarnings` in `conftest.py` doesn't: the test passes with exit code {{out:filter-by-module:exit code, call in conftest.py}}, as if the filter weren't there, because pytest puts its own filters in front when it collects and runs the tests. Whichever place you choose, check it once on a call that you know is deprecated.

Two details matter when you name a module. In pytest's setting the module is a regular expression, matched from the start of the name, so `holiday_check` also covers a module called `holiday_check_two`, and a package's name covers all of its modules. After `-W`, in Python {{version:python}} and in pytest, it's one whole module name, and a pattern or a part of a name matches nothing, without a message. And a file that you run as a script is `__main__`, so a filter on `holiday_check` lets its warning through as a warning.

The repair is short. `cache=None` meant no cache, and a function without the decorator has none, so the decorator goes, and its import with it. The repaired helper passes the same test under the same setting on both releases, with exit code {{out:filter-by-module:exit code, repaired helper with the setting, cachetools 7.3.3}} on 7.3.3 and {{out:filter-by-module:exit code, repaired helper with the setting, cachetools 8.0.0}} on 8.0.0. It can go in before the upgrade, on the old pins, as a change of its own.

**Working rule:** Make a `DeprecationWarning` an error in your tests for the modules that you own, and import each of those modules in at least one test. Leave a dependency's warnings as warnings, and read them in pytest's summary. Some libraries announce a change with `FutureWarning` instead, which this filter doesn't stop: add a second line for it where you use one.

## Which check catches what {#which-check-catches-what}

The import hid a warning, and the diff had no word for a date. Would the other checks have done better? Here are five of them, on cachetools and holidays from the case, and on the two DuckDB releases that [changed what `MERGE` does](#read-notes-against-behaviour).

Two of the five are rules about version numbers, the kind that [chapter 2](#check-the-usual-advice) tested. A major-release rule holds the next major release, and a patch-merge rule lets only patches through. They never look at what changed, so their cells say *held* or *let through*. The other three look: the interface diff, warnings as errors, and an output check, such as the plan's snapshot. For those, *caught* means that the check saw the change, and *missed* that it ran and didn't. No cell says whether the new result is right.

[Example: checks-against-changes](../examples/checks-against-changes.py)

| Check | cachetools 7.3.3 to 8.0.0 | holidays 0.109 to 0.111 | `MERGE`, DuckDB 1.5.2 to 2.0.0 | `MERGE`, DuckDB 2.0.0 to 2.0.1 |
| --- | --- | --- | --- | --- |
| Major-release rule | {{out:checks-against-changes:major-release rule, cachetools 7.3.3 to 8.0.0}} | {{out:checks-against-changes:major-release rule, holidays 0.109 to 0.111}} | {{out:checks-against-changes:major-release rule, DuckDB 1.5.2 to 2.0.0}} | {{out:checks-against-changes:major-release rule, DuckDB 2.0.0 to 2.0.1}} |
| Patch-merge rule | {{out:checks-against-changes:patch-merge rule, cachetools 7.3.3 to 8.0.0}} | {{out:checks-against-changes:patch-merge rule, holidays 0.109 to 0.111}} | {{out:checks-against-changes:patch-merge rule, DuckDB 1.5.2 to 2.0.0}} | {{out:checks-against-changes:patch-merge rule, DuckDB 2.0.0 to 2.0.1}} |
| Interface diff | {{out:checks-against-changes:interface diff, cachetools 7.3.3 to 8.0.0}} | {{out:checks-against-changes:interface diff, holidays 0.109 to 0.111}} | {{out:checks-against-changes:interface diff, DuckDB 1.5.2 to 2.0.0}} | {{out:checks-against-changes:interface diff, DuckDB 2.0.0 to 2.0.1}} |
| Warnings as errors, on the old release | {{out:checks-against-changes:warnings as errors, cachetools 7.3.3 to 8.0.0}} | {{out:checks-against-changes:warnings as errors, holidays 0.109 to 0.111}} | {{out:checks-against-changes:warnings as errors, DuckDB 1.5.2 to 2.0.0}} | {{out:checks-against-changes:warnings as errors, DuckDB 2.0.0 to 2.0.1}} |
| Output check | {{out:checks-against-changes:output check, cachetools 7.3.3 to 8.0.0}} | {{out:checks-against-changes:output check, holidays 0.109 to 0.111}} | {{out:checks-against-changes:output check, DuckDB 1.5.2 to 2.0.0}} | {{out:checks-against-changes:output check, DuckDB 2.0.0 to 2.0.1}} |

The cachetools and holidays columns are opposites. The warning catches the call that the plan never reaches, and the plan catches the date that no warning mentions. Each cell also depends on what its check was given. The output check here reads the plan alone; run on the helper, it would have met the `TypeError`. The interface diff counts a breakage only when it ends in one of the three names that the planner and the helper call: `cached`, `LRUCache` and `country_holidays`. That's a narrow test, because it can't see a class that a call returns.

`MERGE` is where the rules do worst. When a source repeats an `id`, DuckDB 2.0.0 stops with an error, and the releases on either side of it don't. Both rules hold the release that brings the error. Both let through the one that takes it away, because that one is a patch. The output check catches both moves, since {{out:checks-against-changes:shapes that differ in DuckDB's recorded MERGE, DuckDB 2.0.0 to 2.0.1}} of the recorded `MERGE` results differs each time. We compared recorded results and didn't have DuckDB's files to read or run, so the diff and the warnings are marked "not run". That isn't a pass, and in a table of your own it deserves the same words.

A rule's verdict can also turn on one digit. The patch-merge rule for holidays is `{{out:checks-against-changes:range of the patch-merge rule, holidays 0.109 to 0.111}}`, which stops before 0.110. Typed as `~=0.109`, it would accept 0.111, and every later release before 1.0. The major-release rule, `{{out:checks-against-changes:range of the major-release rule, holidays 0.109 to 0.111}}`, can't hold any of those.

We recommend the output check on every upgrade, because it compares what people use and doesn't need to know in advance where a change might be. Add warnings as errors on the modules that you own: it's the only one of the five that can speak before the new release is even out. Keep the interface diff for a release that you already have a reason to look into. A version rule can sort the queue, by saying which updates a person opens first, but it can't say that one is fine.

What none of them covers is code that nothing runs. The helper broke outside every test and every plan, and only a run that imports it could have said so.
