---
chapter_id: trace-each-change-to-its-package
---

# Trace each change to the package that caused it

An upgrade changed five lines of the plan that the planner prints for a lift company's engineers, and [chapter 1](#read-every-changed-line) wrote a library's name beside each. The names were guesses from the kind of value that changed: a UTC time suggests python-dateutil, a phone number suggests phonenumbers. A guess like that can send you to the wrong project's notes. Five libraries moved at once, the package six left and tzdata arrived, so the new UTC time for Hafen, one of the two Berlin sites, could come from python-dateutil or from the zone data that came in with it. Two plans side by side can't separate those two. Moving one thing at a time can, and it leaves each changed line with a cause that a rerun backs, or with an honest "untraced".

## Rerun the old pins first {#rerun-the-old-pins-first}

Before you blame a package, check that the old pins still print their own plan. If a second run prints a different one, something other than an upgrade is moving lines, and every comparison you make after that inherits it. The old pins are our starting point for the whole chapter, and such a set has a name. A **known-good set** is a set of package versions that has been tested together and found to work, kept as the point to compare with or go back to. Ours is the last set of pins whose output someone has checked.

One thing that can vary between two runs is order. Python visits the strings in a set in an order that depends on a hash seed, and each run gets a new seed unless you fix one. A script that prints straight from a set can therefore shuffle its lines with nothing installed or removed. So run the old pins under two seeds on purpose, from the project's folder with the old environment active:

```
PYTHONHASHSEED=0 python planner.py > seed0.txt
PYTHONHASHSEED=1 python planner.py > seed1.txt
diff seed0.txt seed1.txt
```

An empty `diff` is the result you want. The same check on the planner, with the lines counted:

[Example: run-the-old-set-twice](../examples/run-the-old-set-twice.py)

The old pins repeat: of the plan's {{out:run-the-old-set-twice:lines in the plan}} lines, {{out:run-the-old-set-twice:changed lines, seed 0 against seed 1}} differ between the two seeds. Every later run in this chapter uses seed 0, so the seed can't be what separates two plans. Repeating isn't the same as being right, and this step shows only the first.

Both runs were on one machine, so they can't show what the machine itself contributes. Zone rules are the part to watch. Both sets of pins take them from the machine's own zone files when it has them, and [no lock covers those](#what-a-lock-leaves-open). An update to the files could move a UTC time in the plan with no pin moving at all.

You'd notice by comparing with the past instead of with a second seed. Run the old pins on the sites file that you kept, and compare the result with [the plan you kept beside it](#keep-what-the-run-used). If the same pins and the same input no longer print the kept plan, no package did it. Look at the machine's zone files and its Python first.

**Working rule:** Before you trace anything, run the known-good set under two hash seeds, and compare one of those runs with the plan you kept. If either comparison shows a changed line, explain that line first. When the cause is something that's meant to vary, such as today's date in a header, take it out of the comparison and go on.

## Move one package at a time {#move-one-package-at-a-time}

With a known-good set [that repeats](#rerun-the-old-pins-first), the way to test a guess is to move its package and leave the others where they are. A one-at-a-time upgrade moves a single package from the known-good set and compares the output. The only other things allowed to move are the dependencies that the new release itself brings in or drops.

What you're looking for has a name too. A traced cause is the one package whose move alone reproduces a changed line. "Reproduces" asks for more than a difference: the line has to come out exactly as the new pins print it. So each line needs three plans: the old pins' plan, the new pins' plan, and the plan after the single move.

In your own project, copy `old-pins.txt` to `one-move.txt`, change one pin in the copy, and build an environment from the whole file:

```
uv venv one-move
uv pip install --python one-move -r one-move.txt
PYTHONHASHSEED=0 one-move/bin/python planner.py > one-move-plan.txt
diff seed0.txt one-move-plan.txt
```

Here `seed0.txt` is the plan that the old pins printed under seed 0. Start every move from `old-pins.txt` again. A file that still holds the last move tests two packages, and you're back to guessing.

Four of the planner's five libraries can move this way. holidays 0.109 doesn't accept a newer python-dateutil, so python-dateutil moves from a set where holidays is already at 0.111, and is compared with that set's plan. [The next section](#when-a-package-cant-move-alone) shows why that's fair.

[Example: one-at-a-time](../examples/one-at-a-time.py)

Every guess from chapter 1 holds, and each now has a rerun behind it. {{fig:changed-lines-by-package}} has a row for each changed line and a column for each package. A square marks a line that changed when that package moved alone, and a dot marks one that didn't. `Hafen 2` is Hafen's second visit of the quarter, and `report` is the query.

![Each of the five changed lines has one square, in the column of the one package that changes it: python-dateutil for Hafen, phonenumbers for both Marktplatz visits, holidays for Bazaar and sqlglot for the report; cachetools has none](../examples/figures/changed-lines-by-package.svg "Each changed line of the plan, against the packages that change it when they move alone")

Read it down the columns. phonenumbers has {{out:one-at-a-time:changed lines, phonenumbers 9.0.46 alone}} squares, for the two Marktplatz visits. holidays has {{out:one-at-a-time:changed lines, holidays 0.111 alone}}, for Bazaar's visit; sqlglot has {{out:one-at-a-time:changed lines, sqlglot 30.36.0 alone}}, for the query; and python-dateutil has {{out:one-at-a-time:changed lines, python-dateutil 4.0.0 alone, with holidays at 0.111}}, for Hafen's visit on Mar 28. The cachetools column is all dots. That zero belongs to this plan: no line of it depends on what changed in cachetools 8.0.0, and something else in your project still might.

One square in each row isn't yet the whole answer, because the figure is drawn from the single moves. A line that changed only when two packages moved together would be missing from it, and nothing in the figure would show the gap. The full upgrade shows it. The new pins change {{out:one-at-a-time:changed lines, old pins against new pins}} lines, and {{out:one-at-a-time:of those, reproduced by exactly one move}} of them come out character for character under exactly one move. No line of the new plan is left without a cause.

Hafen's line had a second suspect, the zone data, because python-dateutil 4.0.0 brings tzdata in with it. Add tzdata by itself, beside the old python-dateutil, and it changes {{out:one-at-a-time:changed lines, tzdata 2026.6 added alone, with holidays at 0.111}} lines. That clears it, and Hafen's cause is python-dateutil.

**Working rule:** Move one package at a time from the known-good set, then check the moves against the full upgrade, line by line. With dozens of pins, don't start at the top of the list: move the packages that your guesses name, and go on to the others only while a changed line is still unexplained.

## When a package can't move alone {#when-a-package-cant-move-alone}

python-dateutil is the one library that couldn't move from the old pins, because holidays 0.109 requires python-dateutil below 3. Whether anything stops you from installing the pair anyway depends on how you ask. Give pip or uv a file with both pins, and each stops with an error, because no set of releases satisfies it. Ask only for `python-dateutil==4.0.0` in an environment that already holds holidays 0.109, and both install it. pip reports the conflict and still exits with code 0, and uv says nothing until you run `uv pip check`. That's why the commands for [a single move](#move-one-package-at-a-time) install from the whole file.

So the question becomes which move would free python-dateutil, and the answer is in what each holidays release requires. Release 0.110 requires python-dateutil 4 or later, below 5. It would move both packages in one step, and you couldn't tell their changes apart. Release 0.111 accepts any python-dateutil from 2.9.0.post0 to below 5, so it can move while python-dateutil stays where it is. Move holidays to 0.111 first, then, and move python-dateutil from there.

The second move has a starting point of its own, which we call its reference: the set that a move is made from and compared with. For the other four libraries the reference is the old pins. For python-dateutil it's the old pins with holidays at 0.111. Does an answer found there also hold for the old pins? It does if the reference still prints the line as the old pins do, and it does here: holidays 0.111 changes Bazaar's line and leaves Hafen's alone. So Hafen's line starts from the same 00:30 UTC in both, and python-dateutil is the only library that moves it.

That's the property to check whenever you pick a reference. If the reference already had the changed line, no later move would differ from it, and the trace would find no cause at all. And when you report the result, name the reference with it, as "python-dateutil 4.0.0, with holidays at 0.111", so that whoever repeats it starts from the same place.

It would be tempting to say that holidays and python-dateutil changed Hafen's line together, because they had to be installed in a certain order. The order is about what can be installed. The cause is about what changes the line, and holidays, moved alone, didn't change it. Here, reading three requirements was enough to find the order; [chapter 8](#move-one-thing-per-step) lays out every pair that the rules allow, for when reading them isn't.

## Find the first release that changes the line {#find-the-first-release}

A traced cause names a package, and a package may have had several releases between your two pins. python-dateutil had 3.0.0 and 4.0.0. To read the notes for the change, you need the release that made it.

**Release bisection** is a binary search through a package's releases for the first one that shows a change. Each test of the middle release rules out half of those that are left. You need two ends: a reference where the line is unchanged, and a later release where it has changed. Test the release halfway between them. If the line has changed there, the first change is at that release or before it; if not, it's after. At that rate, sixteen releases take four tests. Git's [`git bisect`](https://git-scm.com/docs/git-bisect) does the same for commits. It relies on one thing: once the change appears, it has to stay. If a line changed, changed back and changed again, halving could settle on the wrong release.

Our lists are too short for halving to save anything. Between the ends there's one release of holidays, one of python-dateutil and none of phonenumbers, and for sqlglot we tried the release right after the old pin first. So the script runs each listed release in order, the last one included, which also shows that the change stays.

[Example: bisect-releases](../examples/bisect-releases.py)

| Changed line | Reference | Releases tried, in order | First that changes it |
| --- | --- | --- | --- |
| Bazaar, Mar 22 | the old pins | holidays 0.110 (with the python-dateutil 4.0.0 it needs), holidays 0.111 | {{out:bisect-releases:first release that changes Bazaar 2}} |
| Hafen, Mar 28 | holidays 0.111 | python-dateutil 3.0.0, python-dateutil 4.0.0 | {{out:bisect-releases:first release that changes Hafen 2}} |
| Marktplatz, two visits | the old pins | phonenumbers 9.0.46 | {{out:bisect-releases:first release that changes Marktplatz 1}} |
| The report's query | the old pins | sqlglot 30.32.0, sqlglot 30.36.0 | {{out:bisect-releases:first release that changes report}} |

PyPI has no other final release between each reference and the first one that changes the line, so each of these is the first there is, not only the first we tried.

Bazaar's row needs a second look, because holidays 0.110 can't move by itself: it brings python-dateutil 4.0.0 along. That environment changes Hafen's line and leaves Bazaar's as it was. Could python-dateutil be hiding a change that 0.110 made to Bazaar? No, because the same python-dateutil beside holidays 0.111 leaves Bazaar's change in plain view. So 0.110 didn't change the line, and 0.111 did.

With the release known, the notes are worth opening, and for Hafen they explain everything. python-dateutil's [NEWS for 3.0.0](https://github.com/dateutil/dateutil/blob/3.0.0/NEWS) says that `tz.tzfile` "now follows PEP 495 for times that fall in a gap". A gap is the hour that the clocks skip in spring, and 02:30 on Mar 28, 2027 falls in Berlin's. For such a time [PEP 495](https://peps.python.org/pep-0495/) takes the offset from before the jump, one hour ahead of UTC, unless the time's `fold` is set to 1, and that gives 01:30 UTC. The older release took the offset from after the jump, two hours ahead, and that gives 00:30 UTC. The rule accounts for both of the times that the two plans print.

The other three sets of notes say less than the trace does:

- **holidays 0.111 and phonenumbers 9.0.46:** [chapter 2](#read-notes-against-behaviour) read both sets of notes. One says that the 2027 Holi date was fixed and the other that Germany's phone data was updated, and neither says what the new value is. For holidays, the [pull request](https://github.com/vacanza/holidays/pull/4373) gives both days.
- **sqlglot 30.32.0:** the project's changelog has an entry on keeping the calendar meaning of `TRUNC` across dialects, and none that names T-SQL's `DATETRUNC`. Someone who searched it for the query's new function would conclude that this release wasn't the one.

Bazaar's line now has the clearest trace of the five, and a pull request that gives the reason. It's also the line that is [wrong for the company](#read-every-changed-line), because a cause says where a change came from and not whether you should accept it.

## Put one file back {#put-one-file-back}

The right release can still be a lot to read. Between phonenumbers 9.0.45 and 9.0.46, {{out:one-file-back:package files in both releases that differ}} package files differ, and {{out:one-file-back:package files in one release only}} more are in only one of the two. The [notes](#find-the-first-release) say that Germany's data was updated, along with a dozen other regions'. Which file changed the two Marktplatz lines?

Both lines hold a German number, so the first suspect is the file with Germany's data, `phonenumbers/data/region_DE.py`. That's a guess again, and a rerun can test it by moving one file instead of one package. It takes two runs, because there are two questions. Put the old file into the new release: if the lines go back, they need the new file. Then put the new file into the old release: if the lines change, that file is enough by itself.

[Example: one-file-back](../examples/one-file-back.py)

The file is both needed and enough. 9.0.46 as released changes {{out:one-file-back:changed lines, 9.0.46 as released}} lines. With the old file restored it changes {{out:one-file-back:changed lines, 9.0.46 with the 9.0.45 file restored}}, and 9.0.45 with the new file put in changes {{out:one-file-back:changed lines, 9.0.45 with the 9.0.46 file put in}}, exactly as the full release does. The other files may matter to someone, but not to this plan.

One file is small enough to read, and this one holds the reason. It's a set of patterns, and the first says which digits can be a German number of any kind. Marktplatz's contact was typed as 49 030 23125 512, with the country code and no plus sign. When digits like these fit the first pattern as they stand, phonenumbers, which is ported from Google's libphonenumber ([its release notes](https://github.com/google/libphonenumber/blob/v9.0.46/release_notes.txt)), keeps them whole. When they don't, it takes the 49 off the front and tries the rest. The last two lines of the output show the change: the old pattern accepts all thirteen digits, and the new one doesn't. So the old release kept the 49 as part of the number, and no German number looks like that. The new release reads it as the country code, and what's left is a valid number in Berlin.

Neither project's notes would have told you that, and it's worth more than the file's name. It says which other contacts to look at: the ones that someone typed with a country code and no plus sign.

In your own project, make the swap in an environment that you build for it and delete afterwards, and build it with `uv pip install --link-mode copy`. By default uv may link an environment's files to its cache instead of copying them. When we overwrote the file in one such environment, it changed in a second environment too, and in the next one that we built. An experiment that edits installed files needs files of its own.

## When two packages change one line {#when-two-packages-change-one-line}

Each line of the plan had [one cause](#move-one-package-at-a-time), and that was luck as much as method. Suppose that Hafen's site had been given Marktplatz's contact. Its visit on Mar 28 would then carry a time that python-dateutil changes and a number that phonenumbers changes, on one line. We put that row in a sites file of its own and made the same moves.

[Example: two-causes-one-line](../examples/two-causes-one-line.py)

Two single moves change this line, and neither reproduces it. phonenumbers alone turns the contact into `+493023125512` and leaves the time at 00:30 UTC. python-dateutil alone, with holidays at 0.111, moves the time to 01:30 UTC and leaves the contact as `INVALID(49 030 23125 512)`. Move both, and the line comes out as the new pins print it.

The mistake to avoid is stopping at the first package that changes the line. Someone who tried python-dateutil first would see the line change and write its name down, and dispatch would never hear why the phone number is different. This is where asking for the whole line pays off: after that move the line still doesn't match the new pins' line, so something is left to find. Compare the two field by field, and each leftover field is a new question with its own suspect. The answer here is one cause for the time and another for the contact, and the note on the upgrade should say both.

These two causes at least show themselves one at a time. A harder line would change only when two packages move together, and then every single move leaves it as it was. The full upgrade is the only place where you'd see it: the line differs under the new pins, and under no single move. The planner has no such line, as [the count of reproduced lines](#move-one-package-at-a-time) showed. If yours does, turn the method round. Start from the new pins and put one package back at a time. Each package whose return undoes the change is one that the line needs. When too many packages are involved to do that by hand, [delta debugging](https://www.st.cs.uni-saarland.de/publications/files/zeller-esec-1999.pdf), which Andreas Zeller described in 1999, automates the search for a smallest set of changes that still gives the result.

Some lines will resist all of this, or cost more time than they're worth. Write "untraced" beside such a line, with the moves that you tried. The next person can start from that list, and it's a better thing to hand them than the name of the likeliest package.
