---
chapter_id: upgrade-one-project
---

# Upgrade one project and see what changed

By the end of this chapter you can upgrade a real project, see each line of its output that changed, and write down in five lines whether to take the upgrade.

This book follows one small project throughout: a script that plans maintenance visits for a company that looks after lifts. We call it the planner. It prints a plan of {{out:plan-the-visits:lines in the plan, old pins}} lines for the quarter, and its five libraries have newer releases. Type the new version numbers into its list, install them and run it, and it finishes as it did before, with no error. Yet some of its lines now say something different. One of them sends an engineer out on a public holiday, and it looks tidier than the line it replaced.

Nothing in the run says which lines those are, or whether anyone should care. Someone should: dispatch works from the plan, the engineers' app takes its UTC times, and the accountant runs the query on its last line. So we keep the old plan beside the new one, read each changed line by what it does to one of those people, and only then decide.

## A small planner and its six pins {#the-planner-and-its-pins}

The planner reads its six sites from one file. A row gives a site's country and region, its time zone, the date and time of its first visit, the number of weeks between visits, and a contact number. Every later visit keeps the first one's local time, so Hafen, in Berlin, is visited every 12 weeks at 02:30, and Bazaar, in Mumbai, every 11 weeks at 10:00. The other four are Marktplatz in Berlin, Wharf and Quay in Britain, and Lockhart in New York. From those rows the planner works out every visit in the quarter, moves a visit off any public holiday, converts each local time to UTC, and puts each contact number into the international format. Its last line is the quarter's report query.

Here is the whole plan, on the releases that the planner already uses. Read it once with some care, because every comparison in this book is made against these lines.

[Example: plan-the-visits](../examples/plan-the-visits.py)

After the count come {{out:plan-the-visits:visits in the plan, old pins}} visits and the query. A visit line gives the site, the local date and time, the zone, the UTC time and the contact. Two marks need a word. `moved` means that the visit fell on a public holiday, so the planner took the next day that isn't one. `INVALID(...)` means that the contact number failed validation, and the planner printed it as it was typed, so that dispatch can see what's wrong. Notice what the plan doesn't say: no line names the library that produced it. So this chapter compares whole lines, and leaves the causes for later.

A **dependency** is a separately released package that a project, or another package, needs in order to work. A **release** is one version of a package, published as one or more files that others can install. A **package index** is a server that lists the releases of many packages and offers their files to installers; PyPI is the public one for Python. A **pin** is a rule that allows exactly one version of a package. The planner imports five libraries. It has six pins, because python-dateutil needs a small package that is itself called six, and that makes six a dependency of the planner too. The table sets the old pins beside the new ones.

| Library | Old pins | New pins | What the planner uses it for |
| --- | --- | --- | --- |
| `holidays` | 0.109 | 0.111 | the public holidays of each region |
| `python-dateutil` | 2.9.0.post0 | 4.0.0 | typed times, recurring visits and time zones |
| `six` | 1.17.0 | none | needed by python-dateutil 2.9.0.post0 |
| `tzdata` | none | 2026.6 | zone data that python-dateutil 4.0.0 needs |
| `phonenumbers` | 9.0.45 | 9.0.46 | checking and formatting contact numbers |
| `sqlglot` | 30.31.0 | 30.36.0 | translating the report's query to T-SQL |
| `cachetools` | 7.3.3 | 8.0.0 | caching the holiday lookups |

The new pins have no `six`, because python-dateutil 4.0.0 needs `tzdata` instead, and that takes the sixth place. These releases are real, and the dates are PyPI's: holidays 0.111 came out on Dec 15, 2026, python-dateutil 4.0.0 on Nov 1, 2026, and phonenumbers 9.0.46 on Dec 21, 2026.

The company, its sites and its phone numbers are invented. Every number sits in a block that a regulator keeps for fiction: the two Berlin numbers in the block that [Germany's Federal Network Agency](https://www.bundesnetzagentur.de/DE/Fachthemen/Telekommunikation/Nummerierung/DramaNumbers/artikel.html) keeps for drama productions, Lockhart's in the range that the [North American numbering administrator](https://www.nanpa.com/numbering/555-line-numbers) reserves for fiction, and the London numbers that Wharf and Quay use, and the one for Bazaar, whose contact works at the company's London office, all in the range 020 7946 0000 to 0999, which [Ofcom](https://www.ofcom.org.uk/phones-and-broadband/phone-numbers/numbers-for-drama) keeps for drama on television and radio.

## Build the old environment beside the new {#build-both-environments}

An **upgrade** is the move of a dependency from the release that a project uses to a newer one. In this book it has a second half, checking what changed, and the common habit leaves that out. Install the new pins over the old ones, and the old set is gone, so there's nothing left to check against. You can put it back if someone wrote the old pins down and kept the input, but by then you're reconstructing the plan, not comparing it.

So keep two environments. A **virtual environment** is a folder that points to one Python and holds the packages installed for it, apart from those of every other project on the machine. The old one holds the old pins, the new one holds the new pins, and either can run the planner at any time.

In your own project that takes two commands for each set. `uv venv old` makes the folder, and `uv pip install --python old -r old-pins.txt` installs the pins listed in that file. Do the same for `new`, and leave `old` alone.

This book's examples do it with uv {{version:uv}} and Python {{version:python}}, from package files that the book ships, so the comparison doesn't depend on what the index holds on the day. They also install only what the list names, and that has a catch. Leave six out of the old pins, and the environment still builds. The planner then fails when python-dateutil imports it. `uv pip check --python old` finds the gap before the planner does.

## Run the same sites through both {#same-sites-two-plans}

Before the next example runs, make a prediction. How many of the plan's lines will differ between the old pins and the new, and in which fields? Write the number down, then check it against the printed count.

[Example: upgrade-and-compare](../examples/upgrade-and-compare.py)

Both runs exit with code {{out:upgrade-and-compare:exit code, new pins}} and write nothing to their error output. That says the planner finished, and nothing about what it printed. A changed line is a line of the plan that differs between the two sets, and there are {{out:upgrade-and-compare:changed lines}}: four visits and the report's query.

The comparison pairs lines by position, line 2 with line 2. That's fair only while both plans keep the same lines in the same order. Add one visit near the top, and every line after it pairs with the wrong neighbour and shows as changed. So check the pairs before you read the changes. Here both plans have {{out:upgrade-and-compare:lines, new pins}} lines, and each printed pair names the same site. When rows can come and go, pair them by something that the upgrade can't change, such as the site and the visit's place in that site's own list. The date won't do, because it's one of the things that moved.

That settles how many. Which fields is harder to see here, because a pair of long lines doesn't show where they part, so the next section takes the lines apart.

## Read every changed line {#read-every-changed-line}

A difference isn't yet a judgement. Whether a move is right depends on the company's rules and on the people who rely on the line, and no library's release notes can supply either. So we read each changed line by what it does to a person.

Before the lines one by one, look at the shape of the whole change. The next example lays the visits out as a grid, one row per visit and one column per field, and marks each cell that differs.

[Example: first-upgrade-note](../examples/first-upgrade-note.py)

In {{fig:plan-by-field}} a square is a cell that changed and a dot is one that didn't. Most of the grid is dots: {{out:first-upgrade-note:changed cells}} of {{out:first-upgrade-note:cells in the grid}} cells differ. Bazaar's visit has three of them, its date, its UTC time and its `moved` mark. Hafen has one, in the UTC time, and each Marktplatz visit has one, in the contact. The query isn't a visit, so the grid leaves it out. Most of an upgrade is silence, and what does change is scattered.

![Six cells differ between the two plans, in four fields and four visits; the rest of the grid matches](../examples/figures/plan-by-field.svg "The visits by field, with the cells that differ between the old and new plans marked")

Hafen's second visit, on Mar 28, 2027, is booked for 02:30 local time. That night the clocks in Berlin jump from 02:00 to 03:00, so 02:30 local doesn't occur. The EU's [summer-time directive, 2000/84/EC](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32000L0084), sets the jump at 01:00 UTC on the last Sunday in March. The old pins give the visit 00:30 UTC, which is 01:30 on the clock before the jump. The new pins give 01:30 UTC, which is 03:30 on the clock after it. Both are real times, and neither is the booked 02:30. The engineers' app takes the UTC time, so the engineer who was due at 01:30 by the clock in Berlin is now due at 03:30. Which one the company wants is for the company to say.

Marktplatz has two visits, on Jan 11 and Feb 22, and both carry the contact 49 030 23125 512. On the old pins the planner can't validate that number, so it prints `INVALID(49 030 23125 512)` in its place. On the new pins it prints `+493023125512`, the international form for a valid number. This one is right for the company: dispatch can now ring the number that was typed.

Bazaar is the line that no check in this chapter can judge. The eleven-week cadence from Jan 4 lands on Monday, Mar 22, 2027. On the old pins the planner moves that visit to Tuesday, Mar 23, and marks it `moved`. On the new pins the visit stays on Mar 22, and the line carries no mark. Nothing in the new line looks wrong: the mark is gone, and the visit sits on its booked day. Only someone who knows which holiday list applies can see what's wrong.

Holi falls on two different days in 2027, depending on whose list you read. Maharashtra's gazette of Dec 21, 2026 ([a copy](https://bombaychamber.com/wp-content/uploads/2026/12/Public-Holiday-2027.pdf) on a chamber of commerce's website) makes Monday, Mar 22 a public holiday in the state, as the festival's second day. The central government's [list for its own offices](https://utilities.cept.gov.in/dop/pdfbind.ashx?id=15435) gives Tuesday, Mar 23 for those in Delhi, and lists Holi elsewhere as one of the optional days that a state's committee can pick. The holidays package gives Mar 22 in 0.109 and 0.110, and Mar 23 in 0.111. The release notes for 0.111 say only that the date was fixed, and the [pull request](https://github.com/vacanza/holidays/pull/4373) names the central list as the source. The release came out six days before the state's gazette, so it couldn't have followed it.

Neither list is a mistake, and the release did what its pull request says. But the company's site is in Mumbai, so the company goes by the state's list. For this company the old line was right and the new one is wrong: an engineer would travel to a site on a public holiday. A release can be deliberate, documented and correct for the people who asked for it, and still be wrong for you.

The last changed line is the accountant's. The planner writes its report query in DuckDB's SQL, and sqlglot translates it to T-SQL, the dialect of SQL Server. The old pins write `DATE_TRUNC`, and the new pins write `DATETRUNC`. Microsoft's [DATETRUNC (Transact-SQL)](https://learn.microsoft.com/en-us/sql/t-sql/functions/datetrunc-transact-sql) page says that `DATETRUNC` arrived in SQL Server 2022, and it documents no `DATE_TRUNC` in T-SQL at all. We ran neither query on a server. By the documentation, though, the old line had no version to run on, and the new one runs on 2022 or later. So the new line is no worse for the accountant, and whether it's any better depends on which SQL Server they have.

Put the five lines together, and the upgrade is neither good nor bad. Two lines are better, one is wrong, and two wait for an answer. The last column is a guess from the kind of value that changed. All five libraries moved at once, so nothing here shows a cause, and [chapter 4](#move-one-package-at-a-time) tests each guess.

| Changed line | For the company | Library we suspect |
| --- | --- | --- |
| Hafen, Mar 28 | open: the booked time doesn't exist | python-dateutil, or its zone data |
| Marktplatz, two visits | better | phonenumbers |
| Bazaar, Mar 22 | wrong | holidays |
| The report's query | open: which SQL Server? | sqlglot |

**Working rule:** Read each changed line against your own rules, and against the person who depends on it, before you open the library's notes. The notes say what a release meant to do, and only you can say what the line has to do. When no rule of yours covers a line, write it down as a question for a person, and don't let the new release answer it for you.

## Give both releases one badly typed date {#feed-it-a-bad-date}

[The comparison](#same-sites-two-plans) covered the six rows in the sites file, and every date in them is typed correctly. The next row that someone adds may not be. The planner takes each visit's date and time from the row's first-visit column, where `2027-03-15T12:15` means 12:15 on Mar 15, 2027. Suppose someone types the same moment as `{{out:one-bad-row:typed visit}}`, fourteen digits with no `T` between the date and the time. A person can still read it. What does each set of pins do with it?

[Example: one-bad-row](../examples/one-bad-row.py)

The old pins plan the visit for 21:50, more than nine hours late, and exit with code {{out:one-bad-row:exit code, old pins}}. The planner reads dates with python-dateutil's `isoparse`, and the old release skips the character after the date, whatever it is. Here that's the `1` of `12`, so the time starts one digit late: `21`, then `50`. The new pins stop with `{{out:one-bad-row:error, new pins}}` and exit with code {{out:one-bad-row:exit code, new pins}}.

The error looks like the worse result, and it costs more on the day: the planner builds the whole plan before it prints any of it, so one bad row leaves every site without one. We'd still choose it. Someone has to correct a row before the plan can go out, and that takes a minute. The visit at 21:50 looks like any other line, and the first person to notice is an engineer outside a locked building.

So this is a change for the better, and the comparison couldn't have shown it, because no row in the file was typed that way. Two plans can agree on every line and still come from planners that treat the next row differently. [Chapter 5](#state-a-rule-for-every-input) writes a test that finds inputs like this one without being told which to try.

## Decide, in five lines {#decide-in-five-lines}

A decision on an upgrade fits in five lines: a verdict, what gets better, what has to be put right, and what you still have to ask. For the planner's upgrade they read:

1. Take the upgrade, on one condition.
2. Better: the two Marktplatz visits have a phone number that dispatch can use.
3. The condition: Bazaar's visit goes back to Mar 23 by hand, each time the plan is printed, before anyone uses the plan, because Mar 22 is a holiday on the state's list.
4. To ask the accountant: which SQL Server?
5. To ask the company: what should happen to a visit whose local time doesn't exist?

The verdict is yes, though only two of the five changed lines are plainly better. One is wrong, and a person can put it right before the plan goes out. The other two are open, and neither is a reason to stay, because the old pins had no better answer: they gave Hafen a time that wasn't the booked one either, and wrote the accountant a query that Microsoft's documentation has no place for. [The badly typed date](#feed-it-a-bad-date) counts for the upgrade too, though it's on no line.

The third line is a condition and not a question, since the company already knows which list it goes by. The last two are questions, so each names who has to answer. None of this should live in a note for long: chapter 10 [puts the company's holiday dates into the planner](#set-the-companys-dates) and gives the SQL question [a verdict](#write-the-gate) to stand until the accountant answers, and [chapter 11](#three-patches-for-one-line) turns the answer about Hafen into code.

**Working rule:** Take an upgrade on conditions when every wrong line can be put right by hand before anyone uses the plan, and someone is named to do it. When a wrong line can't be put right that way, write "hold", with the line that holds it and the question whose answer would change that. Put a person beside every question.

## Keep the old plan, its pins and its input {#keep-what-the-run-used}

The comparison worked because the old environment was still there when the new one was built. On a server it usually isn't. The new pins are installed over the old ones, a scheduled job runs, and its log records exit code 0, as it did [in both of our runs](#same-sites-two-plans). The plan goes to dispatch and to the engineers' app looking like any other. The first sign that Bazaar's line has changed is a call from an engineer in Mumbai, outside a building that's closed for Holi.

By then someone will ask what the plan said before. Three things can answer, if you kept them. The first two work only as a pair: the pins that the run used, to build its environment again, and the sites file as it was that day, because the old pins on a changed file print another plan. The third is the printed plan itself, a small text file that answers the question without any rebuilding.

If you keep only one of them, keep the plan, because it needs nothing else to still exist. Then, before the next upgrade is merged, run the old environment and the new one on the same input, as this chapter did. If you keep the old environment's folder for that, keep the Python that it points to as well, because the folder doesn't contain one.

## What is still rough {#what-is-still-rough}

You've now done a whole upgrade, and most of it was by hand. Do it again next month and you'd want better answers to three questions.

*What moved, and why?* We typed the new pins without asking whether [their version numbers](#check-the-usual-advice) had already warned us. A list that someone types can also be wrong, and [a lock file](#lock-the-same-set-twice) is one that nobody types. Our causes are guesses until [each package moves alone](#move-one-package-at-a-time).

*Who notices next time?* This time you did, because you ran a script and read its output. [A stored copy of the plan](#store-the-plan-as-a-snapshot) lets a test do the noticing. Some changes are announced by the library long before they reach a line, in [warnings](#turn-warnings-into-errors) that we never looked for. And a model that shifts all of its predictions a little has no unchanged lines at all, so it needs [another kind of comparison](#compare-with-a-new-seed).

*How do you decide without starting again?* Five libraries moved at once here, and [smaller steps](#move-one-thing-per-step) would have made each line easier to judge. We never asked whether the old pins were [safe to stay on](#match-pins-to-advisories). And a five-line note settles one upgrade, while next Monday's updates need [a rule](#write-the-gate). When a coding agent writes the repair, [its patch](#three-patches-for-one-line) needs checks of its own.

The rest of the book takes these in that order. The planner, its six sites and these {{out:plan-the-visits:lines in the plan, old pins}} lines come along.
