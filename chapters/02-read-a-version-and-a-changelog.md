---
chapter_id: read-a-version-and-a-changelog
---

# Read what a version number and a changelog can tell you

The planner, which books the visits that a lift company's engineers make, moves its phone-number library from 9.0.45 to 9.0.46. Only the last number grew, by one. A release like that is called a patch, and the usual advice is to take patches without looking. Take this one, and the plan's two Marktplatz visits, which used to print their contact as `INVALID(49 030 23125 512)`, print `+493023125512`. That's good for the company, and nobody was told: the run finished as it always does. What could you have known before you ran it? We put that question to the number, then to {{out:jump-against-change:all releases}} releases that our own books took, and then to the notes that came with them, to learn what each one promises, what it leaves out, and which lines to test before you believe them.

## Take a version number apart {#take-a-version-apart}

Start with what the number itself says. [PEP 440](https://peps.python.org/pep-0440/), the standard for Python's version numbers, splits a version at its dots into release parts and compares them as numbers, from left to right. The first three are usually called major, minor and patch, and the first one that differs gives the size of the jump. The code finds that size for each library that the planner imports, then sorts some versions and tries some rules on them.

[Example: read-a-version](../examples/read-a-version.py)

To say which jump changed which line, we borrow an answer from [chapter 4](#move-one-package-at-a-time), which moves each package alone. The phone library made the only patch jump of the five, and that patch changed two of the plan's lines. The two major jumps changed one between them: python-dateutil moved Hafen's visit, and cachetools changed nothing that the plan prints. Five libraries are too few to prove anything about jumps, but they show what a jump is. It describes the release, and the people who numbered that release have never seen your plan.

Compare the parts as numbers, never as text. As text, `9.10.0` sorts before `9.9.0`; as versions, it sorts after. A script that picks the highest version with a plain sort works until some part reaches 10, and then it picks the wrong one.

Letters after the release parts move a version earlier or later. A **pre-release** is a version published for testing ahead of a final release, such as an alpha, a beta or a release candidate. It sorts before that final release, and installers normally skip it. `3.0.0rc1` is one, and a daily development build is treated the same way. A post release, such as the old python-dateutil pin's `2.9.0.post0`, corrects how a version was packaged, and sorts after it. The example's line of constructed versions, none of which was published, shows the whole order.

That order is what a rule on versions works with. A **version specifier** is the part of a requirement that says which versions of a package are allowed, written as one or more comparisons, such as `>=2.9,<4`. The comparison to read with care is `~=`, the compatible-release operator, because what it allows depends on how many parts you type. It fixes every part but the last. `~=2.9` allows 2.10 and stops before 3, while `~=9.0.45` allows 9.0.46 and stops before 9.1. A pin, `==9.0.45`, allows one version.

What a jump promises is a separate matter, and it depends on the project. **Semantic versioning** is a scheme that numbers releases in three parts, major, minor and patch: a new major number announces an incompatible change, a new minor number a compatible addition, and a new patch number only compatible fixes. The promise starts at 1.0.0: before it, any release may break code. [Its specification](https://semver.org/) ties that promise to the [public interface](#diff-two-interfaces) that the project declares. **Calendar versioning** is a scheme in which the version number is built from the release date, often with a counter. It [doesn't try to say](https://calver.org/) whether a release breaks anything. PEP 440 sorts both kinds and doesn't tell you which one you're looking at, so find the project's own policy before you read a promise into its number.

## Check "patches are safe" against 334 releases {#check-the-usual-advice}

The usual advice rests on a patch promising only fixes. Where projects do make that promise, does it hold? A **breaking change** is a change in a package that can stop code written for an earlier release from working, such as a removed function or a new required argument. In this book it means that a call that used to work fails. Two studies of Java libraries on Maven Central looked for changes to a library's interface that could do that to compiled code. [Ochoa and colleagues](https://arxiv.org/pdf/2110.07889) found them in 14.6% of patch upgrades and 37.9% of minor ones. [Raemaekers and colleagues](https://doi.org/10.1016/j.jss.2016.04.008), in an earlier study, found them in 23.8% and 35.7%. So for Java interfaces the advice has something behind it: patches broke less often than minor releases, though far from never. But neither study looked at what a program prints, and that's what happened to the planner. No call failed. Two contacts came out different.

For output we have a source of our own. The record is the public pull requests that moved a pin in the 17 books we publish, over the ten weeks from Oct 21 to Dec 31, 2026. It's young, it's ours, and it's mostly AI and data libraries, so it speaks for our examples and no further. In it, an update is one pull request that moves pins, and a release is one package at one version. When an update edited an example's code or its output, we read the diff and the commit message, and traced the edit to a library if they tied it to one. Nothing was rerun, so "traced" means a careful reading, not a proof.

The next example counts {{out:jump-against-change:all releases}} releases, each once, by the size of the jump. When two books reached the same release by different jumps, it goes under the smaller. "Other" holds jumps in which none of the first three numbers moved.

[Example: jump-against-change](../examples/jump-against-change.py)

| Smallest jump | Releases | Changed an example | Share | 95% interval |
| --- | --- | --- | --- | --- |
| patch | {{out:jump-against-change:patch releases}} | {{out:jump-against-change:patch changed an example}} | {{out:jump-against-change:patch share}} | {{out:jump-against-change:patch interval low}} to {{out:jump-against-change:patch interval high}} |
| minor | {{out:jump-against-change:minor releases}} | {{out:jump-against-change:minor changed an example}} | {{out:jump-against-change:minor share}} | {{out:jump-against-change:minor interval low}} to {{out:jump-against-change:minor interval high}} |
| major | {{out:jump-against-change:major releases}} | {{out:jump-against-change:major changed an example}} | {{out:jump-against-change:major share}} | {{out:jump-against-change:major interval low}} to {{out:jump-against-change:major interval high}} |
| other | {{out:jump-against-change:other releases}} | {{out:jump-against-change:other changed an example}} | {{out:jump-against-change:other share}} | {{out:jump-against-change:other interval low}} to {{out:jump-against-change:other interval high}} |

The size of the jump didn't tell us which releases would change something. Of {{out:jump-against-change:patch releases}} patch releases, {{out:jump-against-change:patch changed an example}} changed an example; among the minor ones, about as many in all, {{out:jump-against-change:minor changed an example}} did. The patch row is generous, too. Two of its releases, `mcp` 2.4.1 and `opentelemetry-sdk` 1.46.2, changed an example only in books that came to them by a minor jump, which leaves {{out:jump-against-change:patch releases that changed an example on a patch jump}} that did it as a patch.

Counts this small leave room for luck, and the 95% interval says how much. If records like this one were drawn again and again, about 95 in 100 of their intervals would contain the true share. A row with few releases has a wide interval, because one release more or less moves its share a long way. {{fig:share-by-jump}} draws each share as a square and its interval as a line. The patch and minor lines cover almost the same range, and the major line, which rests on {{out:jump-against-change:major releases}} releases, is long enough to take in both. This record can't tell the three apart. That isn't evidence that they're equal: a larger record might separate them.

![The patch and minor intervals cover almost the same range, and the major interval is wide enough to contain both, so the record can't separate the three.](../examples/figures/share-by-jump.svg "Share of releases that changed an example, by the smallest jump")

The {{out:jump-against-change:all changed an example}} releases below did very different things. `phonenumbers` 9.0.46 changed how many phone numbers a detector found, `rapidocr` 3.10.1 changed two error rates in text recognition, and `tokenizers` 1.0.0 needed one more call before it would encode anything. Nothing in their numbers says which kind you're getting.

| Smallest jump | Releases traced to a library |
| --- | --- |
| Patch | six, listed below |
| Minor | five, listed below |
| Major | `tokenizers` 1.0.0 |

The six patch releases are `duckdb` 2.0.1, `mcp` 2.4.1, `opentelemetry-sdk` 1.46.2, `phonenumbers` 9.0.46, `presidio-analyzer` 2.2.365 and `rapidocr` 3.10.1. The five minor releases are `deltalake` 1.7.0, `opentelemetry-semantic-conventions` 0.67b2, `sqlglot` 30.36.0, `sqlglot` 30.40.0 and `xgboost-cpu` 3.5.0.

The advice to take patches unread survives because it's usually right: most releases in every row changed none of our examples. What it can't do is tell you which ones will. In production, a bot that merges by the size of the jump alone would have merged `phonenumbers` 9.0.46, and the first person to see the two changed contacts would have been whoever read the plan. You'd notice sooner by comparing the plan before and after each merge.

**Working rule:** Compare the output on every update, patches included, and use the size of the jump to decide how long you spend on the notes. Skip the comparison only for a package whose results never reach anything that you print, store or send, such as a code formatter.

## Read the notes against the behaviour {#read-notes-against-behaviour}

The number couldn't say what changed, so turn to the notes. A **changelog** is a project's own written list of what changed in each release. A **behaviour change** is a change in a package that leaves a call working but makes it give a different result for the same input. It can break code that relied on the old result, without raising an error. That's what you hope to find in the list.

Try it on the release that this chapter opened with. The Python library's own version history leaves most patch releases out, and sends you to Google's libphonenumber, the library that it's a port of. Google's notes for libphonenumber 9.0.46 do cover that release. One line in them lists the regions whose phone data was updated, and DE, for Germany, is among them. That line doesn't say what changed for Germany. But the planner checks two Berlin numbers, so that one line is reason enough to run them through both releases before you merge.

A line can name the very thing you use and still leave out what matters. The [notes for holidays 0.111](https://github.com/vacanza/holidays/releases/tag/v0.111) say in one line that the 2027 dates of Holi and Mahavir Jayanti were fixed. They give neither the new dates nor the list that the dates come from. Even full notes couldn't tell you which list your company goes by, and [chapter 1](#read-every-changed-line) shows why that decides whether the fix is right for you.

And sometimes the page that you'd check first has no line at all. DuckDB, a database that runs inside your program, has a `MERGE` statement that updates, inserts or deletes rows in a target table by matching them against a source table:

```sql
MERGE INTO target USING src ON target.id = src.id
WHEN MATCHED THEN UPDATE SET v = src.v
WHEN NOT MATCHED THEN INSERT (id, v) VALUES (src.id, src.v)
```

Suppose the source holds two rows for the same `id`. Which one should the target keep? DuckDB 2.0.0 stopped with an error, and the [2.0 documentation](https://duckdb.org/docs/2.0/sql/statements/merge_into) still describes that. 2.0.1 doesn't stop. Its [release page](https://github.com/duckdb/duckdb/releases/tag/v2.0.1) names no change to `MERGE`, but it links to an [announcement](https://duckdb.org/2026/11/20/announcing-duckdb-201) that does. The check had made large updates much slower, so 2.0.1 went back to what 1.x did, and its developers expect a fix that keeps both speed and correctness in 2.1. The [pull request](https://github.com/duckdb/duckdb/pull/28701) gives the same reason.

To see what that means for a program, we ran the statement on three versions, once with a source that repeats an `id` and once with a source that doesn't.

[Example: notes-against-behaviour](../examples/notes-against-behaviour.py)

We recorded these results from the PyPI [wheel](#lock-the-same-set-twice) of each version, so DuckDB doesn't run when the example does.

| DuckDB version | One target row matched twice | No target row matched twice |
| --- | --- | --- |
| {{out:notes-against-behaviour:duckdb 1.5.2 version}} | {{out:notes-against-behaviour:duckdb 1.5.2, one target row matched twice}} | {{out:notes-against-behaviour:duckdb 1.5.2, no target row matched twice}} |
| {{out:notes-against-behaviour:duckdb 2.0.0 version}} | {{out:notes-against-behaviour:duckdb 2.0.0, one target row matched twice}} | {{out:notes-against-behaviour:duckdb 2.0.0, no target row matched twice}} |
| {{out:notes-against-behaviour:duckdb 2.0.1 version}} | {{out:notes-against-behaviour:duckdb 2.0.1, one target row matched twice}} | {{out:notes-against-behaviour:duckdb 2.0.1, no target row matched twice}} |

Look at the 3. With a clean source, the statement touches two rows: one that the target has and one that it doesn't, and it returns 2. With the repeat, 1.5.2 and 2.0.1 return 3, because one row was updated twice and counted twice. The announcement warns that the value left in that row can vary, and tells you to make sure that each target row has at most one match. So the version that stopped was telling you about a problem in the data, and the versions that didn't stop let it through.

The size of the jump misleads here as well. The error arrived with a major release, where you'd look for it, and left in a patch. A rule that merges patches unread would take 2.0.1, and a job that had relied on the error to catch repeated rows would go on without it. A check on the output catches both moves, and [chapter 6](#which-check-catches-what) sets it beside the other checks.

**Working rule:** In any changelog, test two kinds of line before you believe them: a line that names something you use, such as a function, a statement, a region or a country, and a line that says a value was fixed, because a fix is a different result for everyone who had the old one. Run the case that the line is about on both versions, with an ordinary case beside it. When the notes are silent about something that you can't afford to have wrong, test it anyway, and look in the announcement and the pull requests for the reason.

## Tell changed files from changed behaviour {#changed-files-or-changed-behaviour}

We found the {{out:jump-against-change:all changed an example}} releases in the [record](#check-the-usual-advice) by looking for edited files, and an edited file is weaker evidence than it looks. A changed file is an edit to an example in a pull request. A changed behaviour is a different result from the same call. Either can come without the other. `tokenizers` 1.0.0 made us edit four example scripts in one book, to add the call that it needs, and no output moved. `rapidocr` 3.10.1 moved two printed error rates, and we edited no code. So what was behind each edit?

[Example: changed-files-or-behaviour](../examples/changed-files-or-behaviour.py)

Most of the edits did come from a library, but not all of them. Of {{out:changed-files-or-behaviour:updates with changed files}} updates that changed an example, we traced {{out:changed-files-or-behaviour:updates by cause, library}} to a library.

| What the diff showed | Updates | One of them |
| --- | --- | --- |
| a library changed something | {{out:changed-files-or-behaviour:updates by cause, library}} | `phonenumbers` 9.0.46 moved the counts that a detector prints |
| only a printed version changed | {{out:changed-files-or-behaviour:updates by cause, version line only}} | an example prints the version of `openinference-semantic-conventions`, and nothing else moved |
| we changed the example ourselves | {{out:changed-files-or-behaviour:updates by cause, ours}} | the update that brought `openai` 3.66.0 also changed how our examples time their calls |

The last two rows are the ones to watch for in your own project. A program that prints its library's version shows a difference on every update, and reviewers learn to wave it through. An edit of your own that travels with an update gets blamed on the library, or hides what the library did. Keep versions out of the output that you compare, and keep your own edits out of the updates.

One caution about the number {{out:changed-files-or-behaviour:updates by cause, library}}: it counts updates here and releases in the table above, and the two agree by chance. One update can bring two of those releases, and `duckdb` 2.0.1 arrived in three updates.

Another {{out:changed-files-or-behaviour:releases with an unclear cause}} releases moved in the same pull requests as one that we traced, and the diff doesn't show whether they changed anything. The example marks them as unclear. They're outside the {{out:changed-files-or-behaviour:releases with a library cause that changed an example}} releases, so read that as the number we traced, not as the most it could be.

A reading of the diff can go no further than that. To show that a package changed a result, move that package alone, leave every other pin where it was, and run again. Until then, write "changed after the upgrade", not "changed because of" it. [Chapter 4](#move-one-package-at-a-time) does this for each of the plan's changed lines.

For the phone library, you could have known this much before the run: the number said that the maintainers thought the release was small, and one line of Google's libphonenumber notes named Germany. Neither said that Marktplatz's contact would become a number that dispatch can ring. You'd still have had to run the plan to learn that, but you'd have known which two lines to look at first.
