---
chapter_id: decide-what-merges-and-roll-out
---

# Decide what merges by itself, and roll out in stages

It's Monday, and eight updates are waiting. Five are for the libraries that the planner imports, the ones that [chapter 1](#read-every-changed-line) moved all at once. One is for XGBoost, which picks the visits that get a second engineer. The last two are the fixes for idna and pygments in the report builder, the copy of the planner that makes a web page. Next Monday brings more, and nobody will work through nine chapters by hand each week. But most of what those chapters decided can be written as a rule that a program applies. Then a person is asked only for what a program can't answer. With the rule written, we switch the planner's sites to the new pins in steps, and find out what going back won't undo.

## Write the rule down as a gate {#write-the-gate}

Which of the eight can go through with nobody watching? An **upgrade gate** is a written rule that says, on set evidence, whether a dependency update may merge by itself or has to wait. Ours gives each update one of three verdicts: merge, look or hold. A *merge* goes through by itself. A *look* waits until a named person has answered a question about it. A *hold* waits until its evidence changes. Here are the eight verdicts, before the rule that gives them:

[Example: gate-an-update](../examples/gate-an-update.py)

| Update | Verdict | Why |
| --- | --- | --- |
| cachetools 8.0.0 | {{out:gate-an-update:cachetools 7.3.3 to 8.0.0, verdict}} | the tests pass and no line changes |
| holidays 0.111 | {{out:gate-an-update:holidays 0.109 to 0.111, no company dates, verdict}} | Bazaar's line changes |
| python-dateutil 4.0.0 | {{out:gate-an-update:python-dateutil 4.0.0, asked alone, verdict}} | asked for alone, it doesn't move |
| phonenumbers 9.0.46 | {{out:gate-an-update:phonenumbers 9.0.45 to 9.0.46, verdict}} | Marktplatz's two lines change |
| sqlglot 30.36.0 | {{out:gate-an-update:sqlglot 30.31.0 to 30.36.0, verdict}} | the report's SQL changes |
| XGBoost 3.5.0 | {{out:gate-an-update:XGBoost 3.4.1 to 3.5.0, verdict}} | {{out:gate-an-update:XGBoost, visits changed on the list}} of the 100 visits on a single fit's list change |
| idna 3.15 | {{out:gate-an-update:idna 3.3 to 3.15, verdict}} | there's no page to compare |
| pygments 2.20.0 | {{out:gate-an-update:pygments 2.7.4 to 2.20.0, verdict}} | there's no page to compare |

One update merges, and seven stop, each for a reason that someone can act on. The rule has eight conditions, and the first one that's true gives the verdict:

1. **Hold** when no pin moved, since [a command can succeed and move nothing](#when-an-update-does-nothing).
2. **Hold** when evidence is missing: the planner stopped, there's no output to compare, or nobody has [asked for advisories](#match-pins-to-advisories) on the new pin that day.
3. **Hold** when a version update is less than three days old. A security update [skips this condition](#wait-or-take-it-now) and no other.
4. **Hold** when a changed line or decision has no traced cause: [moving one package alone](#move-one-package-at-a-time) didn't reproduce it.
5. **Hold** when a new pin has a known advisory. If a fix leaves one open, take [the smallest release that leaves none](#take-the-smallest-fix).
6. **Hold** when a test fails, with [deprecation warnings in the company's own modules](#turn-warnings-into-errors) made into errors.
7. **Look** when a changed line is traced, or when [a decision changed](#decide-what-the-move-means).
8. **Merge** when tests ran and passed, and [the stored plan](#store-the-plan-as-a-snapshot) didn't change. When no test ran, hold.

**cachetools merges because chapter 6 repaired the helper.** With `holiday_check.py` as it was, the plan still doesn't change, but the test that imports the helper fails, and the verdict is {{out:gate-an-update:cachetools 7.3.3 to 8.0.0, helper before its repair, verdict}}. Without that test, the update would have merged over a script that stops.

**holidays passes every check and still stops.** One line changes, its cause is traced, and the project gave its reason. Whether Bazaar's engineer should travel on Mar 22 isn't in any of that. A person compares the day with the state's list, and [gives the planner the company's dates](#set-the-companys-dates).

**sqlglot waits longest.** In chapter 1 someone was watching the run, so the new query could go along with a question beside it. Nobody watches the gate, so here the pin stays until the accountant says which SQL Server runs the report.

A look ends when its person writes the answer in the pull request, with their name and the lines that it covers, and merges it. Dispatch has done that for phonenumbers. If one of those lines reads differently on a later run, the question is open again.

For XGBoost, chapter 7 worked out the answer: take the release, and make the list from averaged scores. The gate can't settle that, so a person writes it in the pull request, with [chapter 7's scale](#decide-what-the-move-means) beside the count: a new training seed alone changes {{out:gate-an-update:XGBoost, visits changed by the training seed alone, fewest}} to {{out:gate-an-update:XGBoost, visits changed by the training seed alone, most}} visits of a single fit's list. The averaged list that chapter 7 keeps has a finer scale. On 3.4.1, two averaged lists already differ by {{out:average-the-scores:visits changed between its two averaged lists, release 3.4.1, data seed 11}} visits, and on 3.5.0 by {{out:average-the-scores:visits changed between its two averaged lists, release 3.5.0, data seed 11}}. Between averaged lists, the upgrade changes no more than the first of those. A scale says how large a move is. It's never a pass mark.

The two holds on the report builder are urgent, because each keeps a pin with published vulnerabilities. We didn't build that web page, so our gate has nothing to compare. Yours would: make the page on both sets of pins the same day, and give a hold like this one a name and a date.

Each verdict is about the pins that the update started from. After a merge, run the gate again for whatever still waits. Once holidays has moved, python-dateutil can move too, and its verdict becomes {{out:gate-an-update:python-dateutil 4.0.0, after holidays 0.111, verdict}}, because Hafen's line changes. Updates that merge one by one can also differ together. Here cachetools and holidays, tried together with the company's dates, still {{out:gate-an-update:cachetools and holidays together, verdict}}.

Before you let a gate merge anything, try to get something past it. This example takes the update that merges and breaks it in {{out:try-the-gate:updates broken}} ways:

[Example: try-the-gate](../examples/try-the-gate.py)

All of them stop. Three of them are quiet, and you'd have to think of them yourself: a visit that the new release adds, an advisory answer from last week, and a test run that never happened. An empty list of failed tests looks the same whether every test passed or none ran, so the code keeps the two apart.

**In production, a gate fails by being overridden.** When a look waits a week, someone answers it without reading, or merges over a hold. Each case looks like a decision. You notice by counting, once a month, the looks answered without a reason and the merges over a hold. If the count grows, find the condition that people work around and fix that.

### Give the planner the company's dates {#set-the-companys-dates}

What do you change when every check is satisfied and the line is still wrong for you? Not the stored plan: accepting the new line would store [a visit on a state holiday](#review-a-snapshot-change). And neither list of holidays [is a mistake](#read-every-changed-line). The planner is what lacks something: a place for the days on which the company doesn't follow the library. That place is a file, `company_days.csv`, with a row for each day and a last column, left out here, that names the source:

```text
country,subdiv,day,holiday,name
IN,MH,2027-03-22,yes,Holi (Second Day)
IN,MH,2027-03-23,no,
IN,MH,2027-04-18,no,
IN,MH,2027-04-19,yes,Mahavir Janma Kalyanak
```

The planner reads the file into a dictionary, and looks there before it uses the library's list:

```python
def is_day_off(day, country, subdiv, company_days):
    return company_days.get((country, subdiv, day), day in public_holidays(country, subdiv, day.year))
```

With the new pins installed, `python case/planner.py case/sites.csv case/company_days.csv` prints the plan with the company's dates. Without the last argument, the planner prints what it always did.

[Example: set-the-state-holiday](../examples/set-the-state-holiday.py)

| Run | Bazaar's second visit | Changed lines |
| --- | --- | --- |
| New pins, no file | {{out:set-the-state-holiday:Bazaar's second visit, new pins, no company dates}} | {{out:set-the-state-holiday:changed lines, new pins, no company dates}} |
| New pins, Mar 22 only | {{out:set-the-state-holiday:Bazaar's second visit, new pins, Mar 22 added}} | {{out:set-the-state-holiday:changed lines, new pins, Mar 22 added}} |
| New pins, whole file | {{out:set-the-state-holiday:Bazaar's second visit, new pins, the company's dates}} | {{out:set-the-state-holiday:changed lines, new pins, the company's dates}} |
| Old pins, whole file | {{out:set-the-state-holiday:Bazaar's second visit, old pins, the company's dates}} | {{out:set-the-state-holiday:changed lines, old pins, the company's dates}} |

Adding the holiday isn't enough. The library still has Mar 23 as a day off, so the visit skips both days and lands on Mar 24. With both March rows it's back on Mar 23, the line stops changing, and the gate's verdict on holidays becomes {{out:gate-an-update:holidays 0.109 to 0.111, with the company's dates, verdict}}.

The April rows are there because someone read the state's list to the end. It puts Mahavir Janma Kalyanak on Apr 19. holidays 0.111 agrees, and 0.109 has Apr 18, so on that day the old release was the one that differed. No check could show it, because the plan ends in March: "nothing changed" is a statement about the visits that you stored. Without the file the two releases disagree on {{out:set-the-state-holiday:days of 2027 on which the releases disagree, without the file}} days of 2027 in Maharashtra, and with it on none. That settles the days on which the releases differ. It doesn't check the days on which both could differ from the state.

Every piece of code that looks up holidays needs the same file. [Chapter 5's test](#store-the-plan-as-a-snapshot) calls `planner.plan(SITES)`, and on holidays 0.111 it still {{out:set-the-state-holiday:snapshot test on holidays 0.111, without the file}}. Give it the file as a second argument, and it {{out:set-the-state-holiday:snapshot test on holidays 0.111, with the file}} with the stored plan as it was. `holiday_check.py` reads the library's list directly, so it needs the same change before anyone relies on its list.

**Working rule:** When a release and the official list that you follow disagree, put the day in a file that the program reads, with its source, and read that list to the end of the year. Name the person who does it again for next year, because these rows say nothing about 2028. Without an official list to cite, ask for an answer first: a row with no source is a guess that every later release inherits.

## What other projects' tests can tell you {#what-other-projects-can-tell-you}

Could a score from other people's projects give the verdict instead? Renovate, an update bot, puts one beside each update, called [Merge Confidence](https://docs.renovatebot.com/merge-confidence/). Its badges show the age of a release, how many of the package's users on Renovate have adopted it, and the percentage of updates whose tests passed. The page says that the percentages are weighted and that the algorithm is private. (We read the page on Dec 31, 2026, and didn't run the bot.)

That's real evidence, and it's about other people's code. None of those projects sends an engineer to Bazaar. A high score for holidays 0.111 would say that many projects took it and that their tests passed. Ours passed too.

Passing tests are weaker evidence than they look, even your own. Hejderup and Gousios put artificial faults into the dependencies of Java projects, in [*Can We Trust Tests To Automate Dependency Updates? A Case Study of Java Projects*](https://arxiv.org/abs/2109.11921), and the projects' tests detected 47% of the faults in direct dependencies and 35% of those in indirect ones. Those are made faults in another language, so don't carry the numbers over to your suite. They do say why the gate compares the plan as well as running the tests.

Use a score to decide what to read first. A low one is a reason to open the release notes before the gate runs, and a high one never turns a look into a merge.

## Run old and new side by side on today's sites {#run-old-and-new-side-by-side}

The gate compares plans for six stored rows. What about the row that someone types this morning? A **shadow run** is a run of a new version on the same real input as the version in use, with its output compared with that version's and never acted on. Web services do the same with live requests, under the names teeing and traffic mirroring. The new version's run has to be harmless: it writes to its own file, and nobody is rung from it.

First decide which pins to try. The rollout can't take sqlglot 30.36.0, whose question is still open, so its pins are the new ones with sqlglot kept at {{out:one-country-first:the report's sqlglot at every step}}. It can take python-dateutil 4.0.0, because the open question there is about one line, and Hafen can stay on the old pins until it's answered. The day's sites are the stored six and one more row, of the kind that a person types in a hurry: Wharf, on Mar 15 at 12:15, as `20270315121500`. The example runs both sets of pins on it, and then again with the time typed as the rest of the file has it.

[Example: run-beside](../examples/run-beside.py)

The rollout's pins print no plan at all. python-dateutil 4.0.0 raises `ValueError` on the compact form, and one row that can't be read stops the plan for every site. The old pins print all {{out:run-beside:compact row, old pins, lines}} lines, and they put the visit at {{out:run-beside:compact row, old pins, time of the visit}}, [the misreading from chapter 1](#feed-it-a-bad-date). So the shadow run finds two problems: a new release that would leave the company without a plan, and a wrong time in the plan that's in use today. It finds them while the old plan is still the one that dispatch reads, so the repair is to type one row again.

With the row retyped, both print {{out:run-beside:retyped row, rollout pins, lines}} lines and put the visit at {{out:run-beside:retyped row, rollout pins, time of the visit}}. {{out:run-beside:retyped row, changed lines}} lines differ: {{out:run-beside:retyped row, lines that changed}}. All of them are in Germany, and all have been traced. That tells you which country not to start with.

**Working rule:** Before each step of a rollout, run that day's rows through both versions. Put the step off when the new version stops on a row, or when a line differs and no trace explains it. When the rows can't be run twice, because the program charges a card or sends a message as it goes, separate the part that computes from the part that acts, and shadow the first.

## Switch one country first {#switch-one-country-first}

Should all six sites switch on the same day? A **staged rollout** is a way to release a new version to one group of users at a time, with a check before each next group. Google's *Site Reliability Workbook* calls the first group a canary, and defines canarying as "[a partial and time-limited deployment of a change in a service and its evaluation](https://sre.google/workbook/canarying-releases/)". The groups that haven't switched are the comparison.

The planner is a script that prints one plan, so a group needs a way to switch alone. Split the sites file by country. Run the switched countries in an environment with the rollout's pins and the rest in the old one, and join the two outputs in the order of the sites file. Each run also prints the report's SQL, and the joined plan needs it once. That works because both environments hold the same sqlglot; with 30.36.0 in one of them, there would be two different reports. The code stops if the two ever differ.

[Example: one-country-first](../examples/one-country-first.py)

| Step | Sites | Changed lines | What the step tries |
| --- | --- | --- | --- |
| India | {{out:one-country-first:India's step, sites}} | {{out:one-country-first:India's step, changed lines}} | the new list with the company's dates |
| Britain | {{out:one-country-first:Britain's step, sites}} | {{out:one-country-first:Britain's step, changed lines}} | the stricter reading of typed times |
| New York | {{out:one-country-first:New York's step, sites}} | {{out:one-country-first:New York's step, changed lines}} | nothing new; more sites on the same pins |
| Germany | {{out:one-country-first:Germany's step, sites}} | {{out:one-country-first:Germany's step, changed lines}} | lines that change; it waits |

India goes first because it's one site with a known right answer. Bazaar's is the only line that depends on the new release and the company's dates together. If someone had left the file out of the run, that line would change at this step, at one site. Britain has no changed line, but Wharf is where the compact time was typed, so its risk is in the next row that someone adds. Then comes New York, and after it {{out:one-country-first:sites on the rollout's pins while Germany waits}} of the six sites are on the new pins.

Germany's step was only tried. Its lines are Marktplatz's two, which dispatch has accepted, and Hafen's, which waits for the company's answer about [the hour that doesn't exist](#read-every-changed-line). {{fig:one-country-first}} shows where that leaves each site: each step moves a few more circles to filled, and Germany's two rows end on a hollow square.

![Six sites in rows and the steps in columns. Bazaar moves to the new pins at India's step, Wharf and Quay at Britain's, and Lockhart at New York's. Hafen and Marktplatz stay on the old pins, marked with hollow squares because switching would change their lines.](../examples/figures/one-country-first.svg "Sites by rollout step: only Germany's would change a line, and Germany waits")

What do you check between steps? The planner prints the whole quarter at once, so comparing plans tells you all that it can before the switch. Only the live step shows whether the people and programs downstream can use the lines. Leave a step in place until dispatch has rung from it and the engineers' app has loaded it. Until then, keep the old environment, because going back is only a matter of running those sites there again.

**In production, the harder case is a store that both versions write to.** The planner has none, since each run prints its own lines. If your two versions share a table or a cache, each reads what the other wrote, and a [rollback](#go-back-and-see-what-stays) leaves the new version's rows behind for the old one. Before the first step, check that the old version can read a row that the new one wrote. If it can't, that has to be fixed first, however small the first group is.

## Go back, and see what stays {#go-back-and-see-what-stays}

What if a step was wrong? A **rollback** is a return to the version that was in use before a change, made when the new one turns out to be wrong. Here that means going back to the previous lock file and rebuilding its environment. Rehearse it before the step that changes lines, which here is Germany's. The rehearsal builds one folder three times: with the old pins, with the rollout's pins for all six sites, and with the old pins again. In the middle, dispatch would ring every contact that has a valid number, to confirm the visit.

[Example: roll-back](../examples/roll-back.py)

The plan comes back whole. {{out:roll-back:changed lines after the switch}} lines change after the switch, and {{out:roll-back:changed lines after the rollback}} after the rollback. What the plan was used for in between doesn't come back:

- **The calls.** Two of the {{out:roll-back:calls made from the switched plan}} would go to Marktplatz, whose contact the restored plan marks `INVALID` again. A person there has been told that an engineer is coming, and nothing in the restored plan says so. Run dispatch from it, and it would ring the other {{out:roll-back:calls that the restored plan would make again}} a second time.
- **The times that were passed on.** The engineers' app has loaded Hafen's visit, and the restored plan has it an hour earlier in UTC.
- **The stored plan,** if you updated it at the switch. Put it back together with the lock, or [the snapshot test](#review-a-snapshot-change) fails on the pins that you've restored.
- **What people changed in the inputs.** The row that was typed again and the company's dates aren't pins, so no lock holds them. Here you want both to stay: on the old pins the dates change {{out:roll-back:changed lines on the old pins if the company's dates went too}} lines.

The last two are files, and version control holds those. The first two are in other people's hands, and the lock has no record of them. Dispatch needs a log of its own, outside the plan: which visit, which number, when, and from which set of pins. With it, going back ends with a short list of people to ring again.

So before a step that changes lines, write down what will be sent, rung or loaded from them, and who corrects each one if you go back. If nobody can correct it, as with a payment, keep that action off until the step has been checked.

For Germany the list has three visits on it: Hafen, and Marktplatz's two. The company can write it today, while all three still run on the old pins and nobody has been rung.
