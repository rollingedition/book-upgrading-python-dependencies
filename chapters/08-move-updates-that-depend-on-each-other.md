---
chapter_id: move-updates-that-depend-on-each-other
---

# Move updates that depend on each other

You type `uv lock --upgrade-package python-dateutil` and press Enter. uv prints a line that says how many packages it resolved, and exits with code {{out:asked-but-not-moved:exit code of uv lock --upgrade-package python-dateutil}}. You asked because the planner, which books a lift company's maintenance visits months ahead, is still on the old python-dateutil. Then you open `uv.lock`, and python-dateutil is still at {{out:asked-but-not-moved:python-dateutil, after}}.

The command didn't fail. uv found a set of releases that satisfies every rule, and it was the set that you already had. So the exit code answered a smaller question than yours. To get the package moved, you have to check the pins and not the status, make uv name the rule that holds them, and find an order that the rules allow, one change at a time. Asking more firmly isn't enough, and it can be worse than silence: with a version added, the same command can succeed by moving another package back by almost a year. And python-dateutil is one update in a queue, so the last question is which of them belong in the same pull request.

## When an update succeeds and does nothing {#when-an-update-does-nothing}

Did it work? Here is the request again, in a project that lists holidays and python-dateutil by name and already has a lock file:

```bash
uv lock --upgrade-package python-dateutil   # ask for a newer python-dateutil
```

uv starts from the pins in `uv.lock` and keeps them where the rules allow it. Naming a package lifts that preference for the one package, so uv may take a newer release of it. It doesn't have to. The other pins aren't frozen either: they're preferences too, and [further on](#move-one-thing-per-step) uv gives one of them up.

The script makes a lock on the old pins, runs the request and reads the pins again. Between the two it moves the cutoff in `pyproject.toml` from Nov 20 to Dec 31, 2026, so that the newer holidays releases are in view as well:

[Example: asked-but-not-moved](../examples/asked-but-not-moved.py)

python-dateutil was at {{out:asked-but-not-moved:python-dateutil, before}} and still is, though the index has {{out:asked-but-not-moved:newest python-dateutil, from uv tree --outdated}}. A **silent no-op** is a command that reports success, changes nothing and doesn't say so. Here it's an update that moves no pin, although a newer release exists.

The sign is a line that's missing. uv prints `Updated`, a name and two versions for each pin that it moves, and this run printed {{out:asked-but-not-moved:lines that report a moved pin}} of them. That doesn't tell you yet whether the package is held back or there's nothing newer to take. A second command does:

```bash
uv tree --outdated --frozen   # the packages in the lock, with "latest" beside each one that has a newer release
```

It obeys your cutoff too, so it leaves out a release that the cutoff hides.

What holds the package back can be in your own `pyproject.toml`, so look there first, for two things:

- **A cap or an exact pin.** With `python-dateutil<3` in your list of dependencies, the request exits with 0 and moves nothing, whatever the other packages allow.
- **The cutoff.** If you set `exclude-newer` as [chapter 3](#choose-a-cutoff-day) does, uv sees no release uploaded after that moment. Asking again next month changes nothing until you move the date.

Naming the version makes uv report either one. `'python-dateutil==4.0.0'` fails against the cap, and uv names both lines as your project's. A version that the cutoff hides fails with a hint that gives the cutoff and the release's upload time.

In production a silent no-op looks like health. A weekly job runs the upgrade, exits with 0 and has nothing to commit, and nobody hears about it. So give the job something that can fail: read the pin after the command, and stop when it isn't the one you asked for.

**Working rule:** Count an update as done when the pin that you asked for is in the lock. If uv printed no `Updated` line, run `uv tree --outdated --frozen`. A package with no `latest` beside it has nothing newer inside your cutoff. One that has it is held, and the next step is to find out by what.

## Read who requires whom {#who-requires-whom}

Your own file is clear, and python-dateutil still doesn't move. Then the rule is in another package. Each release publishes its requirements in its metadata, one `Requires-Dist` line for each, and a line that caps python-dateutil binds every project that installs that release. When one package's rules limit which versions of another can be installed, we call the two updates linked.

You won't read forty packages' metadata to find one line. uv can turn the lock's tree over, so that it starts from the package that's stuck:

```bash
uv tree --invert --package python-dateutil --frozen --universal   # which packages in the lock require python-dateutil
```

`--frozen` reads the lock as it is. Without it, uv first updates the lock if you've edited `pyproject.toml`. `--universal` includes the packages that only another operating system needs, because one `uv.lock` serves them all, and any of them can hold a pin.

The script first does the job by hand, to show what the tree is made from. It opens the wheel of each old pin and keeps the lines about python-dateutil. Then it runs the command:

[Example: who-needs-dateutil](../examples/who-needs-dateutil.py)

Both ways end at one package, {{out:who-needs-dateutil:uv tree, requirer}}. By hand you also see its rule, {{out:who-needs-dateutil:by hand, holidays 0.109 requires python-dateutil}}. The tree names the package and not the rule, and it lists your own project as well, because python-dateutil is in its own list of dependencies. The script leaves that line out.

A package that's installed but isn't in the lock is no suspect. `uv lock` reads the project's rules and the index, never your environment, so something that you added with `uv pip install` can't hold a pin. The same gap runs the other way, and that side catches people: a new lock changes nothing that you run. After each move in this chapter, run `uv sync`, then the planner, and [compare the plan](#review-a-snapshot-change).

## Find the rule in the way {#find-the-rule-in-the-way}

In your project the tree may name one suspect, or ten. To test one, hold it at the version it has and name the release that you want of the other, both in one command:

```bash
uv lock --dry-run --upgrade-package 'python-dateutil==4.0.0' --upgrade-package 'holidays==0.109'
```

`--dry-run` makes it a question: uv prints what it would do and doesn't write the lock. The script runs the command without that option, to check that a failed request leaves the file alone as well:

[Example: who-blocks-it](../examples/who-blocks-it.py)

uv exits with {{out:who-blocks-it:exit code with holidays held at 0.109 and python-dateutil 4.0.0 asked for}} and gives the reason: holidays 0.109 depends on {{out:who-blocks-it:uv's rule for holidays 0.109}}. That's the rule in the way, with the release that states it, and you've opened neither package. python-dateutil 4.0.0 is a blocked update here, one that no set of releases satisfies while another pin stays where it is. The second half matters. Nothing blocks python-dateutil 4.0.0 as such. holidays blocks it, at 0.109.

If the command succeeds, this suspect isn't the one. Hold the next name in the tree and ask again.

What you do with the rule depends on whether a newer release of the suspect drops it. A rule belongs to the release that published it, so checking it again next week tells you nothing while holidays stays at 0.109. The day to ask again is the day that `uv tree --outdated --frozen` puts `latest` beside holidays. Until then, write the rule down next to the update that waits for it. Otherwise the next person runs the same command and meets the same silence.

If you can't wait, ask the project that publishes the cap whether it still needs it. uv has a way past the rule, too. With `override-dependencies = ["python-dateutil==4.0.0"]` under `[tool.uv]`, uv ignores what holidays says about python-dateutil and locks the pair. [uv's page on resolution](https://docs.astral.sh/uv/concepts/resolution/#dependency-overrides) calls overrides a last resort. We agree, because you then run a pair that the holidays release rules out, and `uv lock` no longer tells you so.

## Choose steps that each move one thing {#move-one-thing-per-step}

holidays has three releases in play, and each has a different rule for python-dateutil. When reading the rules one by one doesn't give you an order, lay out every pair. {{fig:allowed-steps-grid}} has a row for each holidays release and a column for each python-dateutil release. A filled square is a pair that the rules allow, and a cross is one that they close. A move goes from square to square, and it can't stop on a cross.

[Example: allowed-steps-grid](../examples/allowed-steps-grid.py)

![Holidays releases by python-dateutil releases: five of nine pairs are allowed, marked by filled squares, and the four closed pairs are crosses; a step-by-step path and a one-command path run from the old pins to the new](../examples/figures/allowed-steps-grid.svg "Which python-dateutil releases each holidays release allows")

Only {{out:allowed-steps-grid:allowed cells}} of the {{out:allowed-steps-grid:cells in the grid}} pairs are open. Start at the old pins, holidays 0.109 with python-dateutil 2.9.0.post0. Every other pair in that row is closed, so python-dateutil can't go first. If holidays goes first, 0.110 is closed as well, because it needs python-dateutil 4. The next one, 0.111, is open, and it allows all {{out:allowed-steps-grid:holidays 0.111, python-dateutil releases allowed}} python-dateutil releases, so from there python-dateutil can move by itself. That's the step-by-step route. The dashed route is a single command, and it ends on the same square.

Your project needs one edit before either route. [Chapter 3's cutoff](#choose-a-cutoff-day) of Nov 20 hides holidays 0.111, so in `pyproject.toml` set `exclude-newer` to `"2026-12-31T00:00:00Z"`. Then take the two steps, and read the plan after each:

```bash
uv lock --upgrade-package 'holidays==0.111'          # step 1: python-dateutil must not move
uv lock --upgrade-package 'python-dateutil==4.0.0'   # step 2: holidays must not move
```

Name the version in both. Without it, step 1 takes the newest release that the cutoff allows. With a cutoff in early December that's 0.110, and it takes python-dateutil along. The script runs the two steps, then goes back to the old lock and runs step 2's command alone:

[Example: an-order-that-works](../examples/an-order-that-works.py)

After step 1, python-dateutil is still at {{out:an-order-that-works:after step 1, python-dateutil}}. Step 2 takes it to {{out:an-order-that-works:after step 2, python-dateutil}}, and what it requires changes with it: the package six leaves the lock, and tzdata {{out:an-order-that-works:after step 2, tzdata}} arrives. The one command ends at the same pins, because uv moves holidays to {{out:an-order-that-works:one command, holidays}} as well.

So why take two steps? Because each one moves one library, and a changed line then has one suspect. Moved alone, holidays 0.111 changes {{out:one-at-a-time:changed lines, holidays 0.111 alone}} line of the plan, Bazaar's. python-dateutil 4.0.0, moved after it, changes {{out:one-at-a-time:changed lines, python-dateutil 4.0.0 alone, with holidays at 0.111}}, Hafen's ([chapter 4](#when-a-package-cant-move-alone) has the trace). Each step gets a snapshot of its own, and you can accept one and refuse the other, which [one snapshot for the whole upgrade](#review-a-snapshot-change) doesn't let you do.

An order makes a change visible. It doesn't make it right. Step 1 is the one that puts Bazaar's visit on the state's holiday, so it needs the repair that [chapter 10](#set-the-companys-dates) makes.

The one command has a worse fault than a mixed snapshot. Run it before you've moved the cutoff, on the project as chapter 3 left it:

[Example: a-pin-that-went-backwards](../examples/a-pin-that-went-backwards.py)

It exits with {{out:a-pin-that-went-backwards:no floor, exit code}}, and python-dateutil is at {{out:a-pin-that-went-backwards:no floor, python-dateutil}}, as you asked. But holidays has gone back to {{out:a-pin-that-went-backwards:no floor, holidays}}, a release from Dec 1, 2025. The cutoff hid the two newer releases that accept python-dateutil 4.0.0, so uv took an older one, which puts no upper limit on it. That follows from how uv works: a rule must hold, and a pin in the lock is only a preference. PyPI gives the same result at this cutoff. Every fix that holidays has published in between is gone, and a fixed vulnerability can come back the same way.

The output does say so, in one line: `{{out:a-pin-that-went-backwards:no floor, uv's line for holidays}}`. Read every `Updated` line for its direction, above all the packages that you didn't name. Better, make the wrong direction impossible. A **floor**, or lower bound, is the oldest release of a package that a project accepts, written into its requirements so that a resolver can't go back past it. Here it's `holidays>=0.109`, in `pyproject.toml`. With the floor, the same command exits with {{out:a-pin-that-went-backwards:with the floor, exit code}}, moves neither pin and names the rule, {{out:a-pin-that-went-backwards:with the floor, uv's rule for holidays}}.

A floor leaves one gap. When no stable release fits, uv [falls back to pre-releases](https://docs.astral.sh/uv/concepts/resolution/#pre-release-handling), and on PyPI, which has development builds of holidays that our index leaves out, the request with the floor took one of 0.110. Put `prerelease = "disallow"` under `[tool.uv]` if you don't want that, and the request fails as it does here.

Floors also keep what you've gained, because `--upgrade-package` leaves no rule behind. After the backward move, a request for a newer holidays took python-dateutil back to where it began. Once your code needs python-dateutil 4, say so in `pyproject.toml`, as `python-dateutil>=4`.

**Working rule:** Before you name a version, give each package that it's linked to a floor at its present pin. Then move one library at a time, and read every `Updated` line before you commit. When the grid has no open square for a single move, as with holidays 0.110, move the two together and judge their changed lines as one change, or wait for a release that opens one.

## Group what has to move together {#group-what-moves-together}

python-dateutil was one update. A project that follows its dependencies has a queue of them, and one way to shorten a queue is to group them. An **update group** is a set of dependency updates put into one pull request, instead of one pull request for each. What does that save, and what does it cost?

[The record](#check-the-usual-advice), our own public pull requests, lets us count both. Suppose that every update that one book merged on one day had been one group:

[Example: group-the-record](../examples/group-the-record.py)

The rule would have saved {{out:group-the-record:pull requests the rule would have saved}} of {{out:group-the-record:updates in the record}} merged pull requests, and paid for them in traces. The largest group holds {{out:group-the-record:largest group, in updates}} updates, and the busiest day moves {{out:group-the-record:most packages moved in one book-day}} packages in one book. A line that changes after such a merge has a suspect for each package, and finding the cause can take [a rerun for each](#move-one-package-at-a-time). The group is also accepted or refused whole. [Renovate's advice on noise](https://docs.renovatebot.com/noise-reduction/) says what follows: if one update breaks the group, the others wait until it passes.

The record also has {{out:group-the-record:open updates, a lower bound}} updates that were open when it was made. That's a lower bound, because an open pull request that conflicts with its main branch isn't in the list. It doesn't make them blocked, either. A queue can be long because nobody has looked at it, and only [a request that fails](#find-the-rule-in-the-way) shows you a rule.

So group by what the rules allow, and not by the day:

| Updates | Pull requests | Why |
| --- | --- | --- |
| Linked, and no single move is open, as with holidays 0.110 | one for both | no allowed pair moves only one |
| Linked, and a single move is open, as with holidays 0.111 | one each, in order | each changed line has one suspect |
| A family that pins its own members exactly | one for the family | no member can move alone |
| Successive builds of one package | one, for the newest | a pin holds one version |
| Everything else | one each | nothing ties them together |

For a family, take OpenTelemetry's Python packages. Each release of [opentelemetry-sdk](https://pypi.org/project/opentelemetry-sdk/) requires opentelemetry-api at exactly its own version, so in a project that pins both, neither can move without the other. Builds are the opposite case. The record has {{out:group-the-record:development builds merged}} development builds of holidays, merged on {{out:group-the-record:days with a development build merged}} days, each in a pull request of its own. A newer build replaces the one before it, so there's nothing to group. Let the newest stand for the rest, and if it changes a line, [search the builds between](#find-the-first-release).

A bot can keep the family together for you. In Dependabot's file, a group has a name and the patterns that belong to it:

```yaml
version: 2
updates:
  - package-ecosystem: "uv"
    directory: "/"
    schedule:
      interval: "weekly"
    groups:
      opentelemetry:
        patterns: ["opentelemetry-*"]   # one pull request for the family; every other package keeps its own
```

By [Dependabot's reference](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference), a group covers version updates only, unless you set `applies-to: security-updates`. In [Renovate](https://docs.renovatebot.com/configuration-options/#groupname), updates that share a `groupName` go into one pull request. Avoid a pattern that matches every package: it's the group by day again, on the bot's schedule.

Both bots can also hold a new release back for some days. A wait changes when an update arrives and not what it has to move with, and [chapter 9](#wait-or-take-it-now) takes up how long is right.

Sorted this way, a queue is made of single moves, and of groups that each have a rule you can point to. For the entry that has sat there for weeks, you don't have to guess. Ask for it by version, hold its neighbour where it is, and uv gives you the line that it's waiting for.
