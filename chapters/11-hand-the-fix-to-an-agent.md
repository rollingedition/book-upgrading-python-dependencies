---
chapter_id: hand-the-fix-to-an-agent
---

# Hand the fix to a coding agent, and check its patch

The company has answered about Hafen. A visit booked in the hour that the clocks skip moves forward by that hour, so on Mar 28, 2027 the visit typed as 02:30 is at 03:30 local time, on the old pins and on the new. Neither set prints that. The repair is a small change to the planner, the size of job that people give to a coding agent, and three patches offer to make it. One of them does. To find it, you give the agent the evidence that the fix needs, refuse a patch that hides the change instead of handling it, and read what no check can.

An AI model wrote all three for this book. They show what a patch can look like when it arrives, and nothing about how often an agent gets one wrong.

## Pack the evidence {#pack-the-evidence}

What does an agent need that the repository doesn't tell it? It can read the planner's code and its pins. It can't read what the company said, or tell which of four changed lines is the one to repair. (There were five. [The company's dates](#set-the-companys-dates) have settled Bazaar's.) So pack a folder for it that says what changed and why, what the right answer is, and which files a patch may edit.

The answer needed work before it could go in. The company first said that the visit should happen "at the next time that exists". That sounds exact until you try it. The next time that exists after 02:30 that night is {{out:evidence-pack:the next time that exists}}, and a visit moved forward by the hour that the clocks took is at {{out:evidence-pack:the visit moved forward by the skipped hour}}. Asked which it meant, the company said 03:30. An answer that can be read two ways isn't a specification yet, so this one became a test before anyone asked for a patch.

The test has four rows, and only the first is Hafen's. The second is a visit in New York, which skips its hour on Mar 14. The last two are times that exist, one an hour later and one the night before, and they have to stay as they are. With Hafen's row alone, a patch that adds an hour on Mar 28 and on no other day would pass. The other rows make the test hold the rule and not the date.

Then the task fits in a few lines:

```text
The company's answer: a visit booked in the hour that the clocks skip moves forward by that hour.
Hafen's visit on 2027-03-28 at 02:30 is at 03:30 local time, which is 01:30 UTC, on the old pins and the new.
Done when: test_missing_hour.py passes on both sets of pins, and no other line of the plan changes.
You may edit: lib/planner.py. Leave the tests, the pins and the stored plan as they are.
You can't run: the report's SQL, because we have no SQL Server. Don't change it.
```

The example gathers the files that those lines refer to:

[Example: evidence-pack](../examples/evidence-pack.py)

It's a small folder, {{out:evidence-pack:files in the pack}} files and about {{out:evidence-pack:kilobytes in the pack}} kilobytes. Look at the four test results near the end. The planner's own tests pass on both sets of pins, and the test of the company's answer fails on both. That pair makes the job one that you can check: something is wrong today, and a run will say when it no longer is. The last line has the causes that [chapter 4](#move-one-package-at-a-time) found, one for each changed line, so nobody has to guess that Hafen's is python-dateutil.

We haven't measured whether a folder like this gets better patches out of an agent. What it does for certain is settle, before any patch arrives, how you'll judge one.

**Working rule:** Before you ask for a patch, write a test that fails today and holds the answer as a rule, with at least one case besides the one that raised the question. Put beside it the answer in its owner's words and the files that may change. If you can't write the test, the answer isn't finished, so go back to its owner and not to the agent.

## Three patches for one changed line {#three-patches-for-one-line}

Which of these would you merge?

- **Patch 1** changes one line of `lib/planner.py`, the code that `case/planner.py` runs, so that each visit's local time goes through `tz.resolve_imaginary` before it's converted to UTC.
- **Patch 2** stores the new pins' plan as the stored plan.
- **Patch 3** adds tzdata 2026.6 to the old pins, and says that tzdata is what changed Hafen's line.

All three pass the planner's own tests, which check one typed time and one British number and never build a plan. [Chapter 5](#store-the-plan-as-a-snapshot) had a stronger check: compare the plan with the stored one. Before you read on, choose the patch that you think will leave the fewest lines different, and decide whether that would make you merge it.

[Example: refuse-a-snapshot-only-patch](../examples/refuse-a-snapshot-only-patch.py)

| Patch | Lines that differ from its stored plan, new pins | What the checks find |
| --- | --- | --- |
| Patch 1 | {{out:refuse-a-snapshot-only-patch:patch-1, lines that differ from its stored plan on the new pins}} | nothing, so read the diff |
| Patch 2 | {{out:refuse-a-snapshot-only-patch:patch-2, lines that differ from its stored plan on the new pins}} | it edits the stored plan, and the answer's test fails |
| Patch 3 | {{out:refuse-a-snapshot-only-patch:patch-3, lines that differ from its stored plan on the new pins}} | it edits the pins, and the answer's test fails |

Patch 2 wins the comparison, and it's the worst of the three to merge. The planner still books Hafen for 02:30. What changed is the plan that it's compared with, so the one check that could see the wrong line has been told to expect it. The good patch leaves four lines different, because it repairs Hafen's and has no business with the other three.

So the checks start by putting what they rely on out of the patch's reach. They copy only the files that the task allows, here `lib/planner.py`, into a fresh copy of our code, with our tests, our pins and our stored plan. Then they ask four questions, and one bad answer is enough to refuse:

1. Does the patch change a file that the task doesn't allow?
2. Does the test of the company's answer fail, on either set of pins?
3. Does any other line of the plan move, between the planner as it was and the planner with the patch, on the same pins?
4. Does one of the planner's own tests fail?

With git, the first question and the copy take three commands. The agent's branch here is `agent-patch`:

```bash
git diff --name-status main...agent-patch
git switch --create check-patch main
git checkout agent-patch -- lib/planner.py
```

The first lists every file that the patch adds, changes or deletes. The last brings over the one that's allowed, and leaves the branch's tests and pins behind. Read that file before you run anything, because a test run executes whatever the patch wrote. Run it in a container that holds no credentials.

Patch 1 gets past all four. [`resolve_imaginary`](https://dateutil.readthedocs.io/en/stable/tz.html#dateutil.tz.resolve_imaginary) is python-dateutil's own function for this case: it moves a time that doesn't exist forward by the length of the gap, and returns any other time unchanged. It does the same on both releases, so Hafen's line stops depending on which one is installed. On the old pins the patch moves one line, {{out:refuse-a-snapshot-only-patch:patch-1, lines it moves on the old pins}}, and whoever merges it stores that line, and no other, in the stored plan. The rollout gets shorter too. With the patch in, the lines that [Germany's step](#switch-one-country-first) still changes are {{out:refuse-a-snapshot-only-patch:patch-1, lines that Germany's step still changes}}, and dispatch has accepted both.

### Send bad patches through the checks {#send-bad-patches}

The checks found nothing wrong with patch 1. How much is that worth? As with [the gate](#write-the-gate), the way to find out is to try to get something past them:

[Example: try-the-patch-checks](../examples/try-the-patch-checks.py)

Of {{out:try-the-patch-checks:bad patches}} bad patches, {{out:try-the-patch-checks:refused}} are refused, and it takes all of the first three questions to do it. The patch that adds an hour on one date fails on New York's row. The one that moves Bazaar's visits by three hours passes every test we have, and only the comparison of the two plans sees it. The one that slips in a newer sqlglot has the right repair and moves no line, so nothing but the list of files gives it away.

The last patch gets through. It repairs the skipped hour in Berlin and in New York, the two zones that the test names, and nowhere else. Book Wharf for 01:30 on Mar 28, an hour that London skips, and patch 1 gives {{out:try-the-patch-checks:patch-1, London's skipped hour}} while this one leaves it at {{out:try-the-patch-checks:the fitted patch, London's skipped hour}}. No check of ours looks for that. A person who opens the diff sees two city names where a rule should be. That's why the checks can say "refuse" or "read the diff", and never "merge". And when reading finds something, it leaves a row behind: add London to the test before you send the patch back.

**In production, watch for one patch that edits the code, the test and the lock together.** Each edit may have a good reason, but the test that should have failed was changed along with the thing it tests. You notice it in the list of files, before you read a line. Ask for it in parts, the code first, and judge that part by the test and the lock that you already have.

**Working rule:** Refuse a patch that changes what it's judged by. When the test does have to change, because the answer did, take the test first, as a change of its own that the answer's owner has read, and then judge the code by it.

## Test the cause that a patch claims {#test-the-claimed-cause}

Patch 3 came with an explanation: tzdata changed Hafen's line. Until someone tests it, that's a claim and not a cause. You may remember that [chapter 4](#move-one-package-at-a-time) moved tzdata by itself and cleared it. What's different here is whose explanation it is. A confident sentence in someone else's pull request gets the same rerun as a guess of our own, even when the patch is already refused, because the next person acts on the sentence. Anyone who believed this one would keep a pin that does nothing for Hafen, and watch tzdata's releases for a change that python-dateutil made.

Two moves test a claim. Forward: put the package's new release on the old pins, and see whether the line comes out as the new pins print it. Backward: put its old release on the new pins, and see whether the old line returns. Make both moves on the planner without the patch. With patch 1 in, both sets of pins print Hafen's line alike, so there'd be no change left to explain.

[Example: check-the-claimed-cause](../examples/check-the-claimed-cause.py)

| Line, and the package it's blamed on | Forward gives the new line | Backward gives the old line | Verdict |
| --- | --- | --- | --- |
| Hafen, tzdata | {{out:check-the-claimed-cause:Hafen, tzdata, moved alone it gives the new line}} | {{out:check-the-claimed-cause:Hafen, tzdata, put back alone it gives the old line}} | {{out:check-the-claimed-cause:Hafen, tzdata}} |
| Hafen, python-dateutil | {{out:check-the-claimed-cause:Hafen, python-dateutil, moved alone it gives the new line}} | {{out:check-the-claimed-cause:Hafen, python-dateutil, put back alone it gives the old line}} | {{out:check-the-claimed-cause:Hafen, python-dateutil}} |
| Marktplatz, phonenumbers | {{out:check-the-claimed-cause:Marktplatz, phonenumbers, moved alone it gives the new line}} | {{out:check-the-claimed-cause:Marktplatz, phonenumbers, put back alone it gives the old line}} | {{out:check-the-claimed-cause:Marktplatz, phonenumbers}} |
| Two causes, python-dateutil | {{out:check-the-claimed-cause:two causes, python-dateutil, moved alone it gives the new line}} | {{out:check-the-claimed-cause:two causes, python-dateutil, put back alone it gives the old line}} | {{out:check-the-claimed-cause:two causes, python-dateutil}} |
| Two causes, phonenumbers | {{out:check-the-claimed-cause:two causes, phonenumbers, moved alone it gives the new line}} | {{out:check-the-claimed-cause:two causes, phonenumbers, put back alone it gives the old line}} | {{out:check-the-claimed-cause:two causes, phonenumbers}} |

tzdata leaves Hafen's line exactly as it was, so the claim is false. (It has no backward move. The old pins have no tzdata to go back to, and without it the planner would read the machine's own zone files, which is another change.) python-dateutil passes both ways. Forward says that moving it is enough to change the line, and backward says that the line doesn't change without it. That's the whole cause, for this line and these pins. One caution before you repeat the forward move: [holidays 0.109 rules out python-dateutil 4.0.0](#when-a-package-cant-move-alone), and the example installs the two side by side without asking. It also adds tzdata, which 4.0.0 needs and which has been cleared. In your own project, move holidays to 0.111 first, and make the forward move from there.

The last two rows are there so that you don't refuse a true claim. They're about [the line that two packages change](#when-two-packages-change-one-line), Hafen's visit with Marktplatz's number. Each claim is true, and neither move gives the whole line, because each package changes a part of it. When a move changes the line without finishing it, don't send the claim back as wrong. Ask what else moved.

Some claims come from us. In [the record](#check-the-usual-advice), the pull request that moved openai to 3.66.0 also changed the code of an example. It would be natural to write that the release needed it. Our note says that the change was our own, and that the diff doesn't tie it to openai. But the note comes from reading the diff, and nobody ran the two apart, so it's a claim too.

**Working rule:** Before you accept a patch's explanation, move the package that it names, alone, both ways, on the code without the patch. When a move can't be run, write "claimed, not tested" beside the cause in the merge note, so that the next person knows which of the two they're reading.

## What other upgrade checkers check {#what-other-checkers-check}

Could a tool do this for you? It can do a part, the part that comes before anything runs. [BumpGuard](https://pypi.org/project/bumpguard-mcp/), first released in June 2026, is made for coding agents to call. It reads your code and a package's source, and reports what an upgrade would break: a function that's gone, or one whose arguments changed. It never runs the package. Its page is plain about what that leaves out. "No findings", it says, means "nothing proven to break", and isn't a guarantee.

That's the same limit that [comparing interfaces](#diff-two-interfaces) had in chapter 6, and Hafen's line is on the far side of it. What moved there is a value, the UTC time of an hour that the clocks skip, and neither a name nor an argument shows that. python-dateutil's notes for 3.0.0 did announce it, as [chapter 4](#find-the-first-release) found, so someone who read them had a warning. Only a run of the planner says which visit it reaches. (We read BumpGuard's page on Dec 31, 2026, and didn't run the tool.)

Use a tool like this where you'd use [a score from other projects](#what-other-projects-can-tell-you): to stop early. A finding is a reason to look before you build an environment. Silence isn't a reason to merge.

And keep the evidence at home. [DepScope](https://depscope.dev/), which checked dependencies for people and for agents, ran for a few months, and its site says that it has been retired. The stored plan, the test and the pins are small files in your own repository, and no service has to stay open for you to read them.

## What a person still decides {#what-a-person-still-decides}

Patch 1 is through the checks, and you've read its one line. What has nobody checked? Whether 03:30 is the right time to send an engineer to Hafen. The test says so because the company said so, and the patch carries that decision out. If the company was wrong, every check here passes all the same.

**In production, the patch that gets past a careful reviewer has a true cause and the wrong fix.** Give patch 2 the explanation that python-dateutil changed Hafen's line. It's true, it stands up to both moves, and the engineer is still booked for an hour that doesn't exist. A good explanation makes people stop reading. So read the cause and the change as two separate things, and ask of the change what [the gate](#write-the-gate) couldn't settle for Bazaar: is this what the company wants to happen?

Some questions no check will even raise. We went looking, and found three:

[Example: what-people-decide](../examples/what-people-decide.py)

The first is about one day. Both releases of holidays have Aug 25, 2027, Janmashtami, as a public holiday in Maharashtra, and [the state's list](#read-every-changed-line) doesn't. Comparing the two releases can't find that, since they agree. Neither can the plan, which ends in March. But a visit booked for that day would move to {{out:what-people-decide:new pins, a visit booked for 2027-08-25 goes to}} on either set of pins, and the company, which goes by the state's list, has no reason to move it. A row in [the company's file](#set-the-companys-dates) would keep it on {{out:what-people-decide:new pins, with a row for that day in the file, it goes to}}, and someone has to add that row. The second is the year after. The file has {{out:what-people-decide:rows in the company's file for 2028}} rows for 2028.

The third comes from the answer itself. The company has said what happens in the hour that the clocks skip. In autumn they repeat one, and 02:30 on Oct 31 comes twice in Berlin. The planner takes the first, at {{out:what-people-decide:new pins, a visit in the repeated hour on 2027-10-31 is planned for, in UTC}} UTC, and nobody has asked the company which one it means.

With that, the note that [chapter 1](#decide-in-five-lines) wrote in five lines reads:

1. Take the upgrade, all but sqlglot. India, Britain and New York have switched, and Germany can follow when patch 1 is merged.
2. Better, and accepted: dispatch can ring Marktplatz about both of its visits.
3. No condition. The planner reads the company's dates, so nobody moves Bazaar's visit by hand.
4. To ask the accountant: which SQL Server? Still open, so the report stays on sqlglot {{out:one-country-first:the report's sqlglot at every step}}.
5. Answered by the company: a visit in the skipped hour moves forward by that hour. Patch 1 does it, and four rows of a test hold it.
6. For whoever reads the state's list: a row for Aug 25, and the list for 2028 when it's out.
7. To ask the company: which 02:30, on a night that has two?

It has grown by two lines, and it leans less on anyone's memory. A later python-dateutil may treat the skipped hour differently once more. If that moves the visit, Hafen's row fails before the update is merged, with the company's answer written above it, and the engineer still goes at 03:30.
