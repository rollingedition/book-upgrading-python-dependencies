---
chapter_id: catch-the-next-silent-change
---

# Catch the next silent change with a snapshot and a property

By the end of this chapter you can make the next silent change fail a test, including one on an input that nobody has typed yet. You'll store a whole output and compare every later run with it, review a failure before you accept it, and write a rule that a test tries on inputs that nobody picked by hand.

A lift company plans its maintenance visits with the planner, and the planner has two tests of its own. They pass on the old pins, and they pass on the new. Yet {{out:ordinary-tests-pass:changed lines in the plan, old pins against new}} of the plan's {{out:snapshot-by-hand:lines in the stored plan}} lines differ between the two, and one of them now sends an engineer to Bazaar on a public holiday. We found that line because [we printed both plans and read them](#same-sites-two-plans), and nobody will do that every week. So this chapter gives the job to tests: one that checks every line of the plan, then one for dates that aren't in any plan yet.

## Why the ordinary tests stayed green {#why-the-tests-stayed-green}

Two passing tests and a changed plan look like a contradiction. Run both on each set of pins and put the plans side by side, and it's clear that nothing is wrong with either result.

[Example: ordinary-tests-pass](../examples/ordinary-tests-pass.py)

The tests pass because each one asks about an input that didn't change. The first checks that the typed time `2027-02-01T07:00` is read as 07:00 on Feb 1. The second checks that the British number `020 7946 0789` is written as `+442079460789`. Both values belong to Quay, and Quay's line is the same in both plans.

They aren't bad tests. Either would fail if a release stopped reading typed times, or stopped writing British numbers. But neither can say anything about an input that it doesn't hold, and this upgrade changed other ones: a German number, a holiday in Mumbai, an hour that doesn't exist in Berlin, a query.

The tempting repair is one more test for each changed line. That covers the lines that we already know about, and the next upgrade may change a different one. Choosing the inputs one at a time means guessing where a library will change, and [a version number is a poor guide to that](#check-the-usual-advice). We want a test that doesn't need the guess.

This matters most where a bot opens the upgrade and a passing run is all that a reviewer sees. Before you trust a suite with an upgrade, take each library in turn and ask which test would fail if its answers changed. Do that for the planner and the gaps show at once. No test takes a holiday from holidays, a query from sqlglot or a UTC time from python-dateutil.

## Store the plan as a snapshot {#store-the-plan-as-a-snapshot}

[The planner's ordinary tests](#why-the-tests-stayed-green) each hold one answer. The test that we want holds all of them: it stores the plan once and compares every later plan with it. An **output snapshot** is a stored copy of a program's output that a test compares with a new run, so that a change in the output makes the test fail, unless the test allows for it. By hand, it's a text file and a comparison line by line.

[Example: snapshot-by-hand](../examples/snapshot-by-hand.py)

All {{out:snapshot-by-hand:changed lines, new pins against the stored plan}} changed lines turn up, each with its line number, and nobody had to say in advance where to look. They're Hafen's second visit, both of Marktplatz's, Bazaar's visit in March, and the report's query.

A snapshot is worth only as much as what you put in it. Store the output that people use, and all of it. A snapshot of one British phone number would pass on both sets of pins, as the ordinary tests do. And read the output before you store it, because from then on the test treats it as right. A snapshot shows that the output is what it was, and never that it was right: the old plan gives Marktplatz a phone number that nobody can ring, and this comparison counts its repair as a change like any other.

A pytest plugin can do the storing, the comparing and the reporting. We use syrupy. In your own project the whole test is a file such as `test_plan.py`, with your function in place of the planner's:

```python
from planner import plan


def test_the_plan_is_as_stored(snapshot):
    assert plan("sites.csv") == snapshot
```

The `snapshot` argument is a fixture that syrupy provides. Install pytest and syrupy in the environment that holds the old pins, then run the test, store the plan, and run the test again:

```
python -m pytest test_plan.py
python -m pytest test_plan.py --snapshot-update
python -m pytest test_plan.py
```

The first run fails, and it should. syrupy treats a missing snapshot as a failure, so a test can't pass by having nothing to compare. The second run writes the plan into a `__snapshots__` folder beside the test, and the third passes. Read the stored file once, then commit the folder with the test, as [syrupy's documentation](https://pypi.org/project/syrupy/8.0.1/) says to. Without it, every run in CI is a first run, and fails.

The next example does all this with the planner on the old pins, then runs the same test on the new pins. Its test is the one above, except that it finds the planner in the book's own folders.

[Example: snapshot-with-syrupy](../examples/snapshot-with-syrupy.py)

On the new pins the test fails. The upgrade that passed every test now stops at one, and nobody had to know which line to watch. Before you act on that failure, though, look at how many of the changed lines it shows. That's where the review starts.

## Review a snapshot change before accepting it {#review-a-snapshot-change}

A snapshot test has failed on the new pins. Before you judge the failure, make sure that you've seen all of it. In [the planner's run](#store-the-plan-as-a-snapshot), {{out:snapshot-with-syrupy:new pins, stored lines in the diff with -vv}} lines of the plan changed, and the diff that pytest printed holds {{out:snapshot-with-syrupy:new pins, stored lines in the default diff}} of them. Below those it says "Full output truncated, use '-vv' to show".

The lines that it left out are the query and Bazaar's visit. So a reviewer who stops at the default diff sees an hour that moved and a phone number put right. The one line that's wrong for the company isn't on the screen. pytest [cuts a long diff short](https://docs.pytest.org/en/stable/how-to/output.html#modifying-truncation-limits) unless it finds that it's running in CI, so the short version appears on your own machine, which is where you decide. Ask for the whole diff every time:

```
python -m pytest test_plan.py -vv
```

Now each changed line needs a verdict, and the test can't give one. It shows that a line changed. Whether the change is right depends on the people who use the line, and for the planner [chapter 1](#read-every-changed-line) has worked that out. Marktplatz's two lines are better. Hafen's visit and the query are open questions. Bazaar's line is wrong: it sends an engineer to Mumbai on a public holiday.

Accepting a change takes one flag, the same one that stored the plan:

```
python -m pytest test_plan.py --snapshot-update
```

The run above does this on a copy of the project. The snapshot is updated, the next run passes, and the stored plan now has a visit on a public holiday. A later release that put that right would fail the test. The flag replaces the whole stored plan, so you can't accept four of its lines and hold back the fifth. That's why we don't use it here. The stored plan stays as it was, and the test goes on failing on the new pins. Two of its lines wait for an answer, and Bazaar's is wrong. For Bazaar the planner is what has to change, and [chapter 10](#set-the-companys-dates) changes it.

When every changed line does have a good verdict, commit the new snapshot together with the pins that caused it. Say in the message which release changed each line, which [a trace](#find-the-first-release) gives you, and who agreed to it. The stored file is text, so the pull request shows its changes as well, and a second person can read them there. Never put `--snapshot-update` in a CI job: it accepts whatever that run printed, and passes.

Developers do accept snapshots without reading them. In [a 2026 preprint on snapshot testing](https://arxiv.org/abs/2610.29549), 10 of the 60 practitioners surveyed named as a drawback that changes get ignored and snapshots get updated by accident. The survey didn't measure how often it happens. In your own project you'd notice it in the history, as a commit that changes a stored snapshot and doesn't say why.

A test that fails every day teaches people to do exactly that. So keep out of the stored output whatever differs between two runs of the same code: a run time, an absolute path, a set printed in its own order. Sort what has no order, and drop the rest before the comparison. The plan contains none of them, and neither does any output in this book, which is why each one comes out the same on every run.

**Working rule:** Read the diff with `-vv` and give every changed line a verdict. Accept the snapshot only when none of them is wrong. If one is, leave the stored output alone and fix the cause. If you can't tell, ask the person who uses the line, and let the test fail until they've answered.

## State a rule that holds for every input {#state-a-rule-for-every-input}

[The stored plan](#store-the-plan-as-a-snapshot) has a blind spot that no review can fix: it holds only the inputs in the sites file. [Chapter 1](#feed-it-a-bad-date) added a visit typed as `20270315121500`, fourteen digits with no `T` between the date and the time, and the old pins planned it for 21:50 instead of 12:15. No row of the sites file is typed that way, so no snapshot of the plan could have shown it.

Nobody can store the right answer for an input that hasn't been typed yet. But you can say something that has to be true of every answer: a typed time is read as typed, or it's rejected. A **property test** is a test that states a rule every result must obey and checks it on many generated inputs, where an ordinary test checks one input against one expected answer. Here a time is rejected when the reader raises `ValueError`, and then someone corrects the row. What breaks the rule is a misread, a value that isn't the time that was typed, because the planner carries on with it.

A day has few enough minutes to try them all. The next example takes the {{out:property-finds-a-misread:minutes in the day}} minutes of Mar 15, 2027, types each one as fourteen digits, and gives it to `isoparse`, the function that the planner reads dates with. Then it hands the same rule to Hypothesis, a library for property tests, which draws its inputs instead of trying them all.

[Example: property-finds-a-misread](../examples/property-finds-a-misread.py)

The bad row wasn't bad luck. The old pins misread {{out:property-finds-a-misread:old pins, fourteen digits, misread}} of the day's minutes, a fifth of them, and reject {{out:property-finds-a-misread:old pins, fourteen digits, rejected}}. They read {{out:property-finds-a-misread:old pins, fourteen digits, read as typed}} as typed. The new pins reject every one, so the rule fails on the old pins and holds on the new. All of this is about the fourteen digits. Typed with the `T`, as in the sites file, every minute is read as typed on both sets of pins.

{{fig:misread-minutes-by-release}} shows which minutes the old pins misread, and they follow a pattern. As in chapter 1, the old release loses the first digit of the hour, and every later digit moves up one place. The hour's second digit and the minute's first digit are read as the hour, so 12:15 becomes 21:50. The result is a possible time only when the hour ends in 0, 1 or 2 and the minute ends in 0 to 5, and those are the blocks of squares. The one dot is 00:00, read as typed, and the rest are rejected. In hours 02, 12 and 22 the squares stop at minute 40, which is read as 24:00, the midnight that ends the day.

![On the old pins the misread minutes form regular blocks, in the hours that end in 0, 1 or 2 and the minutes that end in 0 to 5; on the new pins every minute is rejected](../examples/figures/misread-minutes-by-release.svg "Every minute of one day, typed as fourteen digits: read as typed, misread or rejected by each set of pins")

Now think of testing one time by hand. You'd have found the fault with 12:15. With 09:30 you'd have seen a sensible error, and with 00:00 the right answer. A single test tries one cell of this grid, and four cells in five don't show the fault.

In your own project the rule goes in a test file, such as `test_typed_times.py`. This one needs nothing from the planner:

```python
from datetime import datetime, timedelta

from dateutil.parser import isoparse
from hypothesis import given, strategies as st

MIDNIGHT = datetime(2027, 3, 15)
MINUTES = st.integers(0, 1439)


@given(MINUTES)
def test_fourteen_digits_are_read_as_typed_or_rejected(minute):
    moment = MIDNIGHT + timedelta(minutes=minute)
    try:
        value = isoparse(moment.strftime("%Y%m%d%H%M%S"))
    except ValueError:
        return
    assert value == moment


@given(MINUTES)
def test_the_usual_form_is_read_as_typed(minute):
    moment = MIDNIGHT + timedelta(minutes=minute)
    assert isoparse(moment.strftime("%Y-%m-%dT%H:%M")) == moment
```

With Hypothesis installed beside pytest, run it as before:

```
python -m pytest test_typed_times.py
```

On the old pins the first test fails and the second passes. The report gives the failing input as `minute=1`, which is 00:01, read as 00:10. That's also the first misread of the day when you try the minutes in order, but Hypothesis gets there another way. It draws minutes in no particular order, and shrinks one that fails. **Shrinking** is the step in which a property-testing tool replaces a failing input with simpler ones that still fail, until it finds nothing simpler. So you get a small case to think about, and not whichever minute it happened to draw.

On the new pins both tests pass, and the second is there because of how the first one passes. A reader that rejects everything never misreads, so the first rule alone would accept a release that couldn't read any date at all. When a rule allows a rejection, add a second test, with inputs that have to be accepted.

By default Hypothesis draws 100 inputs for each test. That's plenty when a fifth of them fail. A fault at a single minute of the day would slip past most runs. When you can list the cases, as here, loop over them all, or raise `max_examples` in [Hypothesis's settings](https://hypothesis.readthedocs.io/en/latest/reference/api.html#settings). On your own machine each run draws new inputs, and an input that failed is saved and tried again on the next run. In CI the draws are the same every time. The book's own version of these tests fixes the seed, saves nothing and turns off the time limit, only so that it prints the same on every run. Leave those three settings out of your own tests, as the file above does. With a fixed seed you'd test the same 100 inputs for ever.

In production, a property usually lets you down by never making the bad input. If ours drew only the hours from 03 to 09, it would pass on the old pins, and the report would look no different from a real pass. To check for that, run a new property once against something that you know is wrong. Ours fails on the old pins, so we know that it can.

**Working rule:** Take a rule's right answer from somewhere other than the library under test. These tests make the time first and type it afterwards, so python-dateutil has no say in what's expected. A test that took its public holidays from holidays, and checked that no visit falls on one, would pass on both sets of pins, because the planner takes them from the same place. That rule needs the state's list, written into the project.

## Compare two releases on inputs you made up {#compare-two-releases-on-made-inputs}

Sometimes nobody can state the rule. The typed time has an obvious answer. A string such as an unusual date may not, and no one may have written down what the right answer would be. A **differential test** is a test that gives the same inputs to two versions or implementations of a program and reports where their results differ. It needs no rule, and what it gives you is a list to read.

Two releases of one package can't share an environment, so the next example runs a small script in each, with the same strings, and compares the answers.

[Example: old-against-new](../examples/old-against-new.py)

On the day's minutes, typed as fourteen digits, the two releases of `isoparse` disagree {{out:old-against-new:isoparse, disagreements on the day's minutes}} times. The rule already explains {{out:old-against-new:of those, misread by the old pins}} of those, which are the old pins' misreads. The one that's left is `20270315000000`, midnight. The old pins read it as typed, and the new pins reject it. The rule allows both answers, so the property never mentions it.

Is it a loss? The old release skipped a digit here as well, and got midnight only because every digit that was left is a 0. The [release notes for 4.0.0](https://github.com/dateutil/dateutil/blob/4.0.0/NEWS) say that `isoparse` now requires each field to have exactly the expected number of digits, and that such strings raise `ValueError`. So the project meant it, and the planner loses nothing by it, because no row of its sites file is typed this way.

It could cost someone else a great deal. Suppose that another program exports dates with no time of day, and writes each one as fourteen digits that end in six zeros. The old pins read all {{out:old-against-new:midnights of 2027, read as typed by the old pins}} midnights of 2027 as typed, so that import works, and the new pins reject every row. One odd entry at the end of a list was the only sign. That's why a disagreement isn't a fault until someone reads it, and why the count matters less than the entries.

The count also belongs to the inputs, as much as to the releases. On {{out:old-against-new:generated strings}} more fourteen-digit strings, spread over 2027 and with seconds, the two disagree {{out:old-against-new:isoparse, disagreements on the generated strings}} times. On the same strings `parse`, python-dateutil's general reader, has {{out:old-against-new:parse, disagreements on the generated strings}} disagreements. A project that reads them with `parse` wouldn't see this change. That zero covers one format, on days 1 to 28 of each month, and says nothing about a date that's typed in another way.

So the inputs are the part to spend time on. A list that you make up holds the mistakes that you thought of. Start from the forms that people have typed before, wrong ones included, and add real inputs as soon as you have them, as [chapter 10](#run-old-and-new-side-by-side) does with the day's sites.

Where you can say what's right, write a rule first, because it goes on checking every release after this one. Compare two releases where you can't, or to see what an upgrade changes beyond your rules, and then read every entry that no rule explains.

With the snapshot and the property in place, this upgrade couldn't have passed unnoticed, and a release that starts misreading dates again won't either. What the tests hold is still only what someone gave them. The snapshot would guard Marktplatz's unusable number as firmly as Bazaar's right date, and it goes on failing on the new pins until every changed line has a verdict that the company can accept.
