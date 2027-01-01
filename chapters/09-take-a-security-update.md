---
chapter_id: take-a-security-update
---

# Take a security update, and check what you take

By the end of this chapter you can say which published vulnerabilities a lock holds, take the smallest fix for each, and keep a cutoff from hiding that fix.

The company also runs a report builder, a copy of the planner that turns the quarter's visits into a web page. It still pins idna 3.3 and pygments 2.7.4, which someone chose years ago. Its output has never changed, so no check in this book has had a reason to look at either package, and both have published vulnerabilities. Comparing outputs can't find that. You have to compare the pins with a database, and then ask what a clean answer has read.

## Match the pins to published advisories {#match-pins-to-advisories}

Chapter 1 left open whether the planner's old pins were [safe to stay on](#what-is-still-rough). [OSV](https://osv.dev/), a public database of vulnerability records, held no record for any of the six, or for the six new ones, when we asked on Dec 31, 2026. [PyPI](https://pypi.org/)'s own list, which pip-audit reads, held none either. That means that nobody has published one, not that someone looked: OSV has no record for any version of these packages.

The report builder's two pins get a different answer. An **advisory** is a published record of a known vulnerability in a package. An **affected range** is the set of versions that an advisory lists as vulnerable. A **dependency audit** is a check of a project's package versions against a database of advisories, to find the versions with known vulnerabilities. It compares each pin with the affected ranges. One vulnerability often has two records, one from [GitHub's advisory database](https://github.com/advisories), with a GHSA identifier, and one from the [PyPI advisory database](https://github.com/pypa/advisory-database), with a PYSEC identifier. A **CVE number** is a public identifier for one known vulnerability, given out by the CVE Program so that every database and tool can refer to the same flaw. Each record lists the CVE number, and the other record, among its aliases: an alias is another database's identifier for the same vulnerability. The [OSV schema](https://ossf.github.io/osv-schema/) describes the fields.

[Example: match-an-advisory](../examples/match-an-advisory.py)

Both pins are affected, and each vulnerability is recorded twice. idna 3.3 falls inside {{out:match-an-advisory:idna 3.3, records matched}} records for {{out:match-an-advisory:idna 3.3, advisories behind them (CVE ids)}} CVEs, and pygments 2.7.4 inside {{out:match-an-advisory:pygments 2.7.4, records matched}} records for {{out:match-an-advisory:pygments 2.7.4, advisories behind them (CVE ids)}}. The records are a copy that ships with the book, and it matched the live ones on Dec 31, 2026. To check a record by hand, see whether your pin comes before its fixed release:

| Pin | Record | Fixed in |
| --- | --- | --- |
| idna 3.3 | GHSA-jjg7-2v4v-x38h | {{out:match-an-advisory:idna 3.3, GHSA-jjg7-2v4v-x38h fixed in}} |
| idna 3.3 | GHSA-65pc-fj4g-8rjx | {{out:match-an-advisory:idna 3.3, GHSA-65pc-fj4g-8rjx fixed in}} |
| idna 3.3 | PYSEC-2024-60 | {{out:match-an-advisory:idna 3.3, PYSEC-2024-60 fixed in}} |
| idna 3.3 | PYSEC-2026-215 | {{out:match-an-advisory:idna 3.3, PYSEC-2026-215 fixed in}} |
| pygments 2.7.4 | GHSA-mrwq-x4v8-fh7p | {{out:match-an-advisory:pygments 2.7.4, GHSA-mrwq-x4v8-fh7p fixed in}} |
| pygments 2.7.4 | PYSEC-2023-117 | {{out:match-an-advisory:pygments 2.7.4, PYSEC-2023-117 fixed in}} |
| pygments 2.7.4 | GHSA-5239-wwwm-4pmq | {{out:match-an-advisory:pygments 2.7.4, GHSA-5239-wwwm-4pmq fixed in}} |
| pygments 2.7.4 | PYSEC-2026-2987 | {{out:match-an-advisory:pygments 2.7.4, PYSEC-2026-2987 fixed in}} |

Read every row for a package, because two records of one vulnerability can name different fixes. For CVE-2022-40896 in pygments, the GHSA record names {{out:match-an-advisory:CVE-2022-40896, GHSA record fixed in}} and the PYSEC record {{out:match-an-advisory:CVE-2022-40896, PYSEC record fixed in}}. Each record's description matches its own range: the GHSA record stops the problem short of 2.15.0, and the PYSEC record takes in 2.15.0 itself. We can't tell which is right, and [the smallest fix](#take-the-smallest-fix) for pygments doesn't depend on it. Records also change after they're published. PYSEC-2023-117 dates from July 2023 and was last modified in June 2026, so cite a record with its modified date.

How fast you have to move depends on the code that the advisory touches. The idna records concern how `idna.encode()` handles some crafted hostnames, and the pygments records concern two of its lexers, the parts that colour text in a given language. If your program passes untrusted text to them, test the fix today. If it doesn't, you have more time, but take the fix all the same: what a program passes can change without anyone reading the advisory again.

## Why two audits print 4 and 8 {#why-two-audits-disagree}

You won't match records by hand for a whole lock, and two tools that do it for you give this one different totals. `uv audit` reads the lock. It's experimental in uv {{version:uv}}, and the option switches off the warning that says so:

```
uv audit --frozen --preview-features audit-command
```

pip-audit {{version:pip-audit}} reads a requirements file or an installed environment, and asks PyPI unless you add `-s osv` ([its project page](https://pypi.org/project/pip-audit/) lists the services). The run below gives both tools the same two pins and the same frozen records.

[Example: two-audits](../examples/two-audits.py)

| Tool | What it prints | Count | Exit code |
| --- | --- | --- | --- |
| uv audit, {{version:uv}} | one entry per advisory | {{out:two-audits:uv audit, advisories}} | {{out:two-audits:uv audit (experimental), exit code}} |
| pip-audit, {{version:pip-audit}} | one row per record here | {{out:two-audits:pip-audit, rows}} | {{out:two-audits:pip-audit, exit code}} |

Both found the same vulnerabilities. pip-audit's {{out:two-audits:pip-audit, rows}} rows carry {{out:two-audits:pip-audit, distinct advisory ids in its rows}} distinct identifiers, each printed twice, and those are the advisories that uv lists once. The live services gave the same two totals on Dec 31, 2026.

pip-audit means to merge aliases too. Its code collapses records that share an alias into one result, but at {{version:pip-audit}} it adds every result that it names by a PYSEC identifier without comparing them. All four pairs here include one, so each prints twice. A pair without one prints once. So don't read its rows as a count of anything: count distinct identifiers, and keep each record's fixed release beside its identifier when you make the list of what to fix.

## When a clean audit means little {#when-a-clean-audit-means-little}

Exit code 0 from an audit means that no record matched what it read. It doesn't say what it read, and each of the clean results below comes from reading the wrong thing. The project here lists holidays and cachetools, and someone has also installed pygments 2.7.4 by hand.

[Example: audit-what-is-installed](../examples/audit-what-is-installed.py)

| pip-audit was given | Packages read | Rows | Exit code |
| --- | --- | --- | --- |
| the list | {{out:audit-what-is-installed:the list, packages read}} | {{out:audit-what-is-installed:the list, rows}} | {{out:audit-what-is-installed:the list, exit code}} |
| the list and an invented package | {{out:audit-what-is-installed:the list with an invented package, packages read}} | {{out:audit-what-is-installed:the list with an invented package, rows}} | {{out:audit-what-is-installed:the list with an invented package, exit code}} |
| the environment | {{out:audit-what-is-installed:the environment, packages read}} | {{out:audit-what-is-installed:the environment, rows}} | {{out:audit-what-is-installed:the environment, exit code}} |
| a folder that doesn't exist | {{out:audit-what-is-installed:a folder that doesn't exist, packages read}} | {{out:audit-what-is-installed:a folder that doesn't exist, rows}} | {{out:audit-what-is-installed:a folder that doesn't exist, exit code}} |

Only the environment shows the problem: {{out:audit-what-is-installed:the environment, rows}} rows, for {{out:audit-what-is-installed:the environment, distinct advisories}} advisories. The list is clean because it leaves pygments out. The invented package passes because no database has heard of it, and a private package or a mistyped name passes the same way. The last run read nothing at all, and it exits as a clean audit does.

So audit what's installed, name the folder, and ask for the packages that were read:

```
uvx pip-audit@2.10.1 --path .venv/lib/python3.13/site-packages -f json
```

The JSON lists every package under `dependencies`. If that list is empty, the path is wrong. Never leave the path out: `uvx pip-audit@2.10.1` alone audits the environment that uvx made for pip-audit itself. In a project with both old pins installed, it printed "No known vulnerabilities found" and exited with 0.

A database also has a date. Against the {{out:audit-what-is-installed:records published before the cutoff}} frozen records published before {{out:audit-what-is-installed:cutoff}}, `uv audit` finds {{out:audit-what-is-installed:uv audit, records before the cutoff, advisories}} advisories in the report builder's lock. Against all of them it finds {{out:audit-what-is-installed:uv audit, all records, advisories}}. The lock didn't change between the two.

**Working rule:** Keep three facts with every audit: the packages it read, the database, and the day. In a gate, stop on any exit code but 0, and stop on 0 as well when the package list is empty or lacks a package that you know is installed. A code other than 0 can also mean that the audit itself failed, because pip-audit exits with 1 when it can't reach its service, so read the output before you look for a fix.

## Take the smallest version that fixes it {#take-the-smallest-fix}

An audit tells you to move, and the next question is how far. The smallest fix is the first final release above the pin that no advisory record covers. To find it for a pin of your own, list the package's final releases in version order, leave out any that was yanked or doesn't support your Python, and step up from the pin until no record's affected range holds the release. Check each release against every record for the package, not only against the one that the audit named first.

[Example: smallest-fix](../examples/smallest-fix.py)

The fix comes where the last advisory ends, not the first. idna's CVE-2024-3651 covers releases through {{out:smallest-fix:idna, CVE-2024-3651, last release covered}}, so 3.7 looks like the fix. But CVE-2026-45409 covers releases through {{out:smallest-fix:idna, CVE-2026-45409, last release covered}}, and its record says that the 2024 fix wasn't complete. The smallest fix for idna is {{out:smallest-fix:idna, smallest fix above 3.3}}. For pygments it's {{out:smallest-fix:pygments, smallest fix above 2.7.4}}, because CVE-2026-4539 covers releases through {{out:smallest-fix:pygments, CVE-2026-4539, last release covered}}. Both 2.15.0 and 2.15.1 are inside that range, so the two records that disagree about CVE-2022-40896 change nothing.

In {{fig:smallest-fix-by-advisory}}, each dot is a release, in version order, and each bar is an advisory over the releases that it covers. The hollow ring is the pin. Follow the longer bar to its right-hand end: the square, the smallest fix, is the next dot.

![For idna and for pygments, the smallest fix is the first release after the longer of two advisory bars ends, well past the end of the shorter one and before the newest release.](../examples/figures/smallest-fix-by-advisory.svg "The smallest fix is where every bar has ended")

The report builder pins both packages exactly, so one command for each moves its pin, the lock and the environment. Neither package needs the other, so take them one at a time, and compare the output after each:

```
uv add idna==3.15
uv add pygments==2.20.0
```

Run both audits again afterwards. In a fresh project with these pins, `uv audit` then found nothing in 2 packages, and pip-audit's JSON listed idna 3.15 and pygments 2.20.0 with no vulnerabilities. If either command fails or a pin stays where it was, look for [the rule in the way](#find-the-rule-in-the-way). It may be your own cutoff, which the next section turns to.

We recommend the smallest fix over the newest release because it brings the fewest other changes, which is why [chapter 4](#move-one-package-at-a-time) moved one package at a time. It's still an upgrade. Compare the output, and trace any changed line before you accept the move.

## Wait three days, or take it now {#wait-or-take-it-now}

A **waiting period** is a set number of days between a release's upload and the first day that you accept it. It gives other people time to find a problem first. A **security update** is an update taken to remove a known vulnerability, by moving a package to a version that isn't affected by it. Every day that it waits is a day more on a vulnerable release. [Chapter 3](#choose-a-cutoff-day) gave you a setting that makes releases wait, the cutoff in `pyproject.toml`, and that setting can't tell a fix from any other release.

Suppose that the report builder allowed `idna>=3.3`, and its cutoff was written on May 1, 2026. idna 3.15 was uploaded on May 12. The next example tries each way of asking for the fix.

[Example: a-cutoff-hides-a-fix](../examples/a-cutoff-hides-a-fix.py)

| Step | Exit code | idna in the lock |
| --- | --- | --- |
| `uv lock --upgrade-package idna` | {{out:a-cutoff-hides-a-fix:ask for a newer idna, exit code}} | {{out:a-cutoff-hides-a-fix:ask for a newer idna, idna in the lock}} |
| `uv lock --upgrade-package idna==3.15` | {{out:a-cutoff-hides-a-fix:ask for 3.15 by number, exit code}} | {{out:a-cutoff-hides-a-fix:ask for 3.15 by number, idna in the lock}} |
| the same, exempted on the command line | {{out:a-cutoff-hides-a-fix:exempt on the command line, exit code}} | {{out:a-cutoff-hides-a-fix:exempt on the command line, idna in the lock}} |
| `uv lock`, run next | {{out:a-cutoff-hides-a-fix:the next plain uv lock, exit code}} | {{out:a-cutoff-hides-a-fix:the next plain uv lock, idna in the lock}} |
| `uv lock`, exempted in `pyproject.toml` | {{out:a-cutoff-hides-a-fix:a plain uv lock after that, exit code}} | {{out:a-cutoff-hides-a-fix:a plain uv lock after that, idna in the lock}} |

Two of these steps report success and leave you vulnerable. The first stays on {{out:a-cutoff-hides-a-fix:ask for a newer idna, idna in the lock}} and never mentions the cutoff. The fourth is worse, because it takes away a fix that you already had: the exemption was an option on one command, so the next `uv lock` drops it and moves idna back. uv prints one line about the move from 3.15 to 3.13, and exits with 0. When the package is on your own list, asking for the fix by number makes a hidden one stop with an error, and the error's hint names the setting to use. When another package brings it in, that isn't enough. We asked for idna 3.15 the same way in a project that lists only requests, and uv exited with 0: it went back to requests 2.15.1, which doesn't require idna, and removed idna from the lock.

Write both halves into `pyproject.toml`, the fixed version and the exemption:

```toml
[project]
name = "report-builder"
version = "0.0.0"
requires-python = ">=3.13"
dependencies = ["idna>=3.15"]

[tool.uv]
exclude-newer = "2026-05-01T00:00:00Z"
exclude-newer-package = { idna = "2026-05-13T00:00:00Z" }
```

The exemption is idna's own cutoff, the first midnight in UTC after the fix was uploaded. It holds through every later `uv lock`. The requirement guards it: delete the exemption too early, and `uv lock` exits with {{out:a-cutoff-hides-a-fix:exemption deleted too early, exit code}} and leaves the lock at {{out:a-cutoff-hides-a-fix:exemption deleted too early, idna in the lock}}. If another package brings idna in, add `idna>=3.15` to your own list all the same. A line in uv's `constraint-dependencies` guards less: when we tried one with requests and no exemption, uv exited with 0 and went back to requests 2.15.1 again.

Delete the exemption once the main cutoff has passed that date, because by then it holds idna back. With the cutoff at Dec 31 and the exemption left in, `uv lock --upgrade` stays on {{out:a-cutoff-hides-a-fix:cutoff moved on, exemption left in, idna in the lock}}. Without it, idna moves to {{out:a-cutoff-hides-a-fix:cutoff moved on, exemption deleted, idna in the lock}}. The next fix would be hidden by the line that let in this one.

Update bots have waiting periods too, and theirs exempt security updates. Dependabot's [default cooldown](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference) is three days, for version updates only. Renovate's [minimum release age](https://docs.renovatebot.com/key-concepts/minimum-release-age/) is skipped for security updates, though its documentation warns that a package manager's own release age still applies when the lock is written. We ran neither bot. The exemption helps only where security updates are switched on: both bots need the repository's dependency graph and Dependabot alerts, and Dependabot needs [its security updates](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-security-updates) enabled. For Python, Dependabot also can't update an indirect dependency, as idna often is, when the package that requires it would have to move too.

You won't see a held fix, because no pull request opens for it. Look for the absence: an advisory on a pin, a fixed release on PyPI, and nothing in the queue. Compare each audit with the open pull requests. In Renovate's settings, look for a `minimumReleaseAge` inside [`vulnerabilityAlerts`](https://docs.renovatebot.com/configuration-options/), where the default is null.

How long should everything else wait? You can count how often another release follows closely, and the next example does, over the final releases of idna and pygments.

[Example: wait-three-days](../examples/wait-three-days.py)

| Package | Final releases with a newer one | Newer one uploaded within three days |
| --- | --- | --- |
| idna | {{out:wait-three-days:idna, final releases that have a newer one}} | {{out:wait-three-days:idna, of which the newer one came within three days}} |
| pygments | {{out:wait-three-days:pygments, final releases that have a newer one}} | {{out:wait-three-days:pygments, of which the newer one came within three days}} |
| both packages | {{out:wait-three-days:both packages, final releases that have a newer one}} | {{out:wait-three-days:both packages, of which the newer one came within three days}} |

The next release came less than three days later in {{out:wait-three-days:both packages, of which the newer one came within three days}} of {{out:wait-three-days:both packages, final releases that have a newer one}} cases. The count doesn't say why, or that the earlier release was bad, so it gives no reason to wait three days rather than two or seven. Nor can a wait promise to catch a malicious release. In [a 2023 study of malicious PyPI packages](https://arxiv.org/pdf/2309.11021), 28% of those collected had been on the index for more than two months before they were detected.

What follows is our judgement, not a result. We wait three days because that's Dependabot's default, and one habit is easier to keep than two. We exempt every security update. The cost is that you take a release that few people have tried, so give it the comparison that any upgrade gets.

**Working rule:** Make version updates wait three days, and never make a security update wait for its age. Write the exemption where the wait is written: beside the cutoff in `pyproject.toml`, in the bot's settings, and in the rule that says what merges, as [chapter 10](#write-the-gate) does. If a fix changes a line that you can't accept, keep the old pin only with a written reason and a date to look again.

## Check where a file came from {#check-where-a-file-came-from}

The fix is a file that wasn't in your lock before, and the lock can't vouch for it. [Chapter 3](#what-a-lock-leaves-open) showed what a hash does: the installer stops on a file whose bytes differ from the locked ones. When a new file enters a lock, though, its hash can't warn you, because the lock takes the hash from the index at that moment. From then on, it shows that everyone installs that same file. [Dependency pins](https://rollingedition.com/securing-llm-applications-and-agents/s/dependency-pins), in the free book *Securing LLM Applications and Agents*, separates the two controls: a version pin says which release you get, and a hash says which file.

Who built the file is a separate question, and an attestation speaks to it. An **attestation** is a signed statement about a file, such as which workflow built or published it. Anyone who downloads the file can check the signature, to confirm who made the statement and that it's about exactly that file. [PEP 740](https://peps.python.org/pep-0740/) brought them to Python package indexes, and the [packaging specification](https://packaging.python.org/en/latest/specifications/index-hosted-attestations/) keeps the rules. On PyPI, a certificate names the signer, such as the workflow that a project publishes from, and you still decide whether that's the one you expected. The signature doesn't say that the source is clean.

The report builder's two fixes show how far that gets you. On Dec 31, 2026, [PyPI](https://pypi.org/) had an attestation for the wheel of idna 3.15 and none for the wheel of pygments 2.20.0. A missing attestation isn't a warning, since many projects publish without one. It means that for pygments you're trusting PyPI to have served what the project uploaded, as you did for every pin before it.
