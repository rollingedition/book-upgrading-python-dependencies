---
chapter_id: measure-how-far-the-numbers-move
---

# Measure how far the numbers move, and whether it matters

By the end of this chapter you can measure how far an upgrade moves a model, say whether that's a large move, and decide what to do with the model and with the list it produces.

Some visits run past their booked time. The lift company sends a second engineer to 100 of them in advance: the 100 that its overrun model scores as most likely to run late. Then it tried an upgrade of XGBoost, the library that fits the model, from {{out:same-model-two-releases:xgboost version, environment for 3.4.1}} to {{out:same-model-two-releases:xgboost version, environment for 3.5.0}}, and {{out:same-model-two-releases:visits changed, data seed 11, training seed 0}} of those visits left the list. As many others came in.

Nothing else had changed. The visits, the settings and the code were the same, and the model trained without an error. Did the upgrade break it? And which 100 visits should get the second engineer? To answer, we'll count what changed, find the cause, and try to undo it.

## Count the decisions that changed {#count-changed-decisions}

How do you compare two models that score every visit and agree exactly on none? We'll try the obvious ways on one fit from each release, with the same settings. The visits are generated: 4,000 of them, each with one of 12 types of lift, four measurements, and whether it overran. The model trains on the first 3,200 and scores the other 800, and the list of 100 is drawn from those. In the output, data seed 11 names the set of visits that we treat as the company's. The training seed [comes in later](#compare-with-a-new-seed).

[Example: same-model-two-releases](../examples/same-model-two-releases.py)

Comparing every score, as [a snapshot](#store-the-plan-as-a-snapshot) would, fails everywhere: {{out:same-model-two-releases:rows differing at four decimals, data seed 11, training seed 0}} of the {{out:same-model-two-releases:rows in the test set, data seed 11}} scores differ at four decimals. We call this numerical drift: how far a program's numbers move between two releases on the same input. A test that fails on every row doesn't say which rows matter.

So allow some drift? A **tolerance** is the largest difference at which two numbers still count as equal, so that a comparison can pass over differences too small to matter. Someone has to choose it. Is 0.01 too much for the score of a visit? Nobody at the company could say, because nobody acts on a score. Whatever tolerance we picked, the test would tell us about our choice and not about the model.

The loss is one number for the whole model: how far its scores are from what happened, on average, so lower is better. It falls from {{out:same-model-two-releases:loss, release 3.4.1, data seed 11, training seed 0}} to {{out:same-model-two-releases:loss, release 3.5.0, data seed 11, training seed 0}}. By that measure the new model is a little better, which is good to know and doesn't help. The loss can't say which visits moved.

What the company acts on is the list, so that's the place to count. {{out:same-model-two-releases:visits changed, data seed 11, training seed 0}} visits left it, and because it always holds 100, as many others came in. Each of those {{out:same-model-two-releases:visits with a different decision, data seed 11, training seed 0}} visits is a decision change, an input that gets a different decision from two runs. They come in pairs, one out and one in, so from here on we count pairs and say that {{out:same-model-two-releases:visits changed, data seed 11, training seed 0}} visits changed. A visit's rank within the list doesn't count, because all 100 get the same second engineer.

Research papers [have a name and a measure for this](https://papers.nips.cc/paper_files/paper/2016/hash/dc5c768b5dc76a084531934b34601977-Abstract.html). **Prediction churn** is the share of inputs that get a different prediction from two versions of a model, whichever version is right. Here that's {{out:same-model-two-releases:visits with a different decision, data seed 11, training seed 0}} of {{out:same-model-two-releases:rows in the test set, data seed 11}}.

Perhaps the visits that left were barely on the list. That would be a comfort, and it isn't so. Only {{out:same-model-two-releases:changed visits from old ranks 91 to 100, data seed 11, training seed 0}} of the {{out:same-model-two-releases:visits changed, data seed 11, training seed 0}} came from the last ten places, and {{out:same-model-two-releases:changed visits from old ranks 1 to 50, data seed 11, training seed 0}} came from the top half. The highest of them had rank {{out:same-model-two-releases:best old rank among the changed visits, data seed 11, training seed 0}}.

One more thing can change a list, and it needs no upgrade: another machine. Adding the same numbers in a different order can change the last digits of the sum, which [XGBoost's FAQ](https://xgboost.readthedocs.io/en/stable/faq.html) gives as a reason for slightly different results between runs. In finished scores that's harmless here. The 100th and 101st scores are {{out:same-model-two-releases:gap at rank 100, release 3.4.1, data seed 11, training seed 0}} apart on the old release and {{out:same-model-two-releases:gap at rank 100, release 3.5.0, data seed 11, training seed 0}} on the new one, thousands of times more than a change in the seventh decimal. During training, though, the same digits could tip the choice of a split, and we haven't measured how far that goes. So fit both releases on one machine, as we did. And if a list changes when nobody upgraded anything, ask first whether it was made somewhere else.

**Working rule:** Compare two models by the decisions that people act on, and count the ones that changed. Compare the scores themselves only where people use the score, as they use a price or a forecast. Then someone can say what difference matters, and a tolerance has a reason.

## Prove that the new default did it {#prove-the-default-did-it}

A third of [the list](#count-changed-decisions) changed after the upgrade. To say that it changed because of the upgrade, we need a cause that we can switch on and off. [Chapter 6](#what-an-interface-diff-misses) left a suspect: a default that XGBoost 3.5.0 sets in its compiled code, where an interface diff can't see it.

The default concerns columns that hold categories, such as the type of lift. A tree can split such a column in two ways. A **one-hot split** is a decision-tree split on a categorical column that separates one category from all the others. A **partition split** is a decision-tree split on a categorical column that divides the categories into two groups of any size. So the first asks whether a lift is of one type, and the second whether its type is in one group of types. The setting `max_cat_to_onehot` says which one to use: a column with fewer categories than that number gets one-hot splits, and any other gets partition splits. In 3.4.1 it's {{out:force-the-new-default:max_cat_to_onehot in the saved settings, release 3.4.1}}, so the company's 12 types of lift were divided into groups. In 3.5.0 it's {{out:force-the-new-default:max_cat_to_onehot in the saved settings, release 3.5.0}}, [the largest 32-bit number](https://github.com/dmlc/xgboost/blob/v3.5.0/src/tree/param.h), so every type is tested by itself. The change is deliberate. The [release notes](https://xgboost.readthedocs.io/en/stable/changes/v3.5.0.html) call one-hot splits more consistent and generally more accurate.

If this is the whole cause, the old release with the new value forced on it should give the new release's scores. It's the test that [chapter 4](#put-one-file-back) made with a file, made here with a setting. We run it on the company's visits and on two more generated sets, with ten fits on each, and keep one comparison with nothing forced as the control.

[Example: force-the-new-default](../examples/force-the-new-default.py)

It does, to the last bit, in all {{out:force-the-new-default:fits compared, all data seeds and training seeds}} comparisons. With nothing forced, {{out:force-the-new-default:control, 3.4.1 with no forcing, rows differing at four decimals, data seed 11, training seed 0}} scores differ. So that one setting accounts for the whole move, and for how far it goes: every score, and {{out:same-model-two-releases:visits changed, data seed 11, training seed 0}} visits on the list. The proof has one limit. Both sides of it used one-hot splits, so it says nothing about how the two releases make a partition split, and that will matter [when we try to go back](#try-the-way-back).

How would you find such a default without a suspect? The release notes and the [parameter reference](https://xgboost.readthedocs.io/en/stable/parameter.html) each give it a line, and no Python signature shows it. But a fitted model records every setting that it used, including the ones that you never set. Write them to a file after your usual fit, once on each release:

```python
import json
from pathlib import Path

import xgboost as xgb

# booster is your fitted model; from a scikit-learn one, take model.get_booster()
settings = json.loads(booster.save_config())
Path(f"settings-{xgb.__version__}.json").write_text(json.dumps(settings, indent=1, sort_keys=True))
```

Then compare the two files as you would any two versions of a text. For the company's model, `max_cat_to_onehot` is the only setting in both files whose value differs. A few entries are only in the newer file, and the version number has moved, as it should.

**Working rule:** Before you read a model's new results, compare its saved settings from both releases. Where a value differs, force the new one on the old release and see whether the difference goes away. Where none does, the cause is in the library's code, and [bisecting its releases](#find-the-first-release) is the way to find it.

## Try the way back {#try-the-way-back}

[One setting changed the list](#prove-the-default-did-it), so one setting should change it back. The [release notes](https://xgboost.readthedocs.io/en/stable/changes/v3.5.0.html) name it: `max_cat_to_onehot=4` restores the previous behaviour. We add it to the company's settings on 3.5.0, and compare the result with the old release.

[Example: restore-the-old-way](../examples/restore-the-old-way.py)

The recipe brings the list closer, and doesn't bring it back. On the company's visits, {{out:restore-the-old-way:visits changed, with the recipe, data seed 11, training seed 0}} still change, where {{out:restore-the-old-way:visits changed, without the recipe, data seed 11, training seed 0}} did without it, and {{out:restore-the-old-way:rows differing at four decimals, with the recipe, data seed 11, training seed 0}} of the 800 scores still differ. The other two sets go the same way:

| Set of visits | Visits changed, new default | Visits changed, recipe |
| --- | --- | --- |
| 11, the company's | {{out:restore-the-old-way:visits changed, without the recipe, data seed 11, training seed 0}} | {{out:restore-the-old-way:visits changed, with the recipe, data seed 11, training seed 0}} |
| 23 | {{out:restore-the-old-way:visits changed, without the recipe, data seed 23, training seed 0}} | {{out:restore-the-old-way:visits changed, with the recipe, data seed 23, training seed 0}} |
| 37 | {{out:restore-the-old-way:visits changed, without the recipe, data seed 37, training seed 0}} | {{out:restore-the-old-way:visits changed, with the recipe, data seed 37, training seed 0}} |

The loss on the same sets:

| Set of visits | Loss, 3.4.1 | Loss, 3.5.0 | Loss, 3.5.0 with the recipe |
| --- | --- | --- | --- |
| 11, the company's | {{out:restore-the-old-way:loss, release 3.4.1, data seed 11, training seed 0}} | {{out:restore-the-old-way:loss, release 3.5.0, data seed 11, training seed 0}} | {{out:restore-the-old-way:loss, release 3.5.0 with the recipe, data seed 11, training seed 0}} |
| 23 | {{out:restore-the-old-way:loss, release 3.4.1, data seed 23, training seed 0}} | {{out:restore-the-old-way:loss, release 3.5.0, data seed 23, training seed 0}} | {{out:restore-the-old-way:loss, release 3.5.0 with the recipe, data seed 23, training seed 0}} |
| 37 | {{out:restore-the-old-way:loss, release 3.4.1, data seed 37, training seed 0}} | {{out:restore-the-old-way:loss, release 3.5.0, data seed 37, training seed 0}} | {{out:restore-the-old-way:loss, release 3.5.0 with the recipe, data seed 37, training seed 0}} |

The setting does what it says. Both releases [compare the number of categories with it](https://github.com/dmlc/xgboost/blob/v3.5.0/src/common/categorical.h) in the same way, so the types of lift are divided into groups again. What has changed is how the groups are made. Before XGBoost divides the categories, it sorts them by a weight. [In 3.4.1](https://github.com/dmlc/xgboost/blob/v3.4.1/src/tree/split_evaluator.h) that weight includes the regularisation term, `reg_lambda`, and [in 3.5.0](https://github.com/dmlc/xgboost/blob/v3.5.0/src/tree/split_evaluator.h) it doesn't. Another order gives other groups. The release notes don't list that change.

A rerun can test this too. With `reg_lambda` at 0 on both releases there's no term to leave out, and with the recipe added, {{out:restore-the-old-way:fits with bit-identical raw scores, recipe on 3.5.0 and reg_lambda 0 on both, training seed 0}} fits match to the last bit. So the sort is all that the recipe leaves different. It isn't a way back either, because a model without regularisation isn't the company's model.

Is closer good enough? We'd say no. On all three sets the recipe's loss is higher than the new default's, so the company would give up what the release improved and still not have its old list. The setting also fixes only which kind of split is used, and not the code that makes the split, which is what changed here. Use the recipe when you need partition splits for a reason of your own, and then judge the result as a new model.

So 3.5.0 can't give the old list back. Before anyone misses it, there's a question that nobody has asked about it: how firm was it?

## Compare the move with a new seed's {#compare-with-a-new-seed}

The upgrade changed {{out:seed-noise:visits changed between releases, data seed 11, training seed 0}} of the 100 visits, and [the old list can't be had back](#try-the-way-back). Is {{out:seed-noise:visits changed between releases, data seed 11, training seed 0}} a lot? That depends on how far the list moves when nobody upgrades anything.

Something can move it. The company's settings train each tree on a random 80% of the visits and a random 80% of the columns, a usual guard against overfitting. A **training seed** is the number that starts the random choices made while a model is fitted, such as which part of the data each step uses. With the same data, settings, software and hardware, the same seed usually repeats the fit. Keep it, and the same release makes the same list every time. Change it, and you get another model that's as good a candidate as the first. The company's seed is 0, for no reason beyond that a seed has to be something. The data seed is a different thing. It fixes which visits are generated, so each of our three sets has its own, and we only ever compare lists from the same set.

Now stay on the old release, with the same visits and the same settings, and change the training seed from 0 to any other number. How many of the 100 visits change? Write down your guess, and then look.

[Example: seed-noise](../examples/seed-noise.py)

About as many as the upgrade changed. The **seed spread** is the range of results that a model gives when only its training seed changes. Here the result is the number of visits changed from seed 0's list, over nine other seeds, and the table adds the mean.

| Set of visits | Upgrade, at seed 0 | New seed, 3.4.1 | New seed, 3.5.0 | Upgrade, at each of ten seeds |
| --- | --- | --- | --- | --- |
| 11, the company's | {{out:seed-noise:visits changed between releases, data seed 11, training seed 0}} | {{out:seed-noise:visits changed from seed 0's list, release 3.4.1, data seed 11, training seeds 1 to 9}} | {{out:seed-noise:visits changed from seed 0's list, release 3.5.0, data seed 11, training seeds 1 to 9}} | {{out:seed-noise:visits changed between releases, data seed 11, training seeds 0 to 9}} |
| 23 | {{out:seed-noise:visits changed between releases, data seed 23, training seed 0}} | {{out:seed-noise:visits changed from seed 0's list, release 3.4.1, data seed 23, training seeds 1 to 9}} | {{out:seed-noise:visits changed from seed 0's list, release 3.5.0, data seed 23, training seeds 1 to 9}} | {{out:seed-noise:visits changed between releases, data seed 23, training seeds 0 to 9}} |
| 37 | {{out:seed-noise:visits changed between releases, data seed 37, training seed 0}} | {{out:seed-noise:visits changed from seed 0's list, release 3.4.1, data seed 37, training seeds 1 to 9}} | {{out:seed-noise:visits changed from seed 0's list, release 3.5.0, data seed 37, training seeds 1 to 9}} | {{out:seed-noise:visits changed between releases, data seed 37, training seeds 0 to 9}} |

On the first two sets, the upgrade's number is inside both releases' seed spreads. On the third, {{out:seed-noise:visits changed between releases, data seed 37, training seed 0}} is more than any new seed changed on the old release, and inside the spread on the new one. Over all ten seeds, the upgrade changes slightly more visits on average than a new seed does on two of the three sets. So "about as many as a new seed" is as much as these numbers support, and "the same" would be wrong.

{{fig:seed-noise}} draws the company's set. Each dot compares one new seed's list with seed 0's on the same release, and the square compares the two releases at seed 0. A move that no seed could make would put the square to the right of every dot. It's inside their range, on both releases.

![The upgrade's square lies within the range of the dots that new training seeds give on each release](../examples/figures/seed-noise.svg "Visits changed on the company's set: a new training seed on each release, and the upgrade")

That changes what the alarm was about. On the old release, only {{out:seed-noise:visits on all ten lists, release 3.4.1, data seed 11}} visits are on the lists of all ten seeds, and {{out:seed-noise:visits on at least one of the ten lists, release 3.4.1, data seed 11}} are on at least one. The company never had the 100 riskiest visits. It had one draw out of many, and there was nothing exact to go back to.

None of this says that the upgrade did nothing. It changed how the model splits its categories, and [the forced fits prove it](#prove-the-default-did-it). The seeds don't take that back. They show how large the change is beside a choice that the company had been making all along, without knowing that it was one.

## Decide what the move means {#decide-what-the-move-means}

The company sends 100 second engineers either way. What it has to decide is which release makes the list, and how. For both, the measure that counts is how many visits on the list really overrun. Our visits are generated with that answer, so we can count it for every list. For your own, count it once the visits have happened.

[Example: decisions-that-change](../examples/decisions-that-change.py)

| Set of visits | Overruns on the list, 3.4.1 | Overruns on the list, 3.5.0 | Seeds where 3.5.0 catches more / fewer | Seeds where its loss is lower |
| --- | --- | --- | --- | --- |
| 11, the company's | {{out:decisions-that-change:overruns on the list, release 3.4.1, data seed 11, training seeds 0 to 9}} | {{out:decisions-that-change:overruns on the list, release 3.5.0, data seed 11, training seeds 0 to 9}} | {{out:decisions-that-change:training seeds where 3.5.0 catches more, data seed 11}} / {{out:decisions-that-change:training seeds where 3.5.0 catches fewer, data seed 11}} of 10 | {{out:decisions-that-change:training seeds where 3.5.0 has the lower loss, data seed 11}} of 10 |
| 23 | {{out:decisions-that-change:overruns on the list, release 3.4.1, data seed 23, training seeds 0 to 9}} | {{out:decisions-that-change:overruns on the list, release 3.5.0, data seed 23, training seeds 0 to 9}} | {{out:decisions-that-change:training seeds where 3.5.0 catches more, data seed 23}} / {{out:decisions-that-change:training seeds where 3.5.0 catches fewer, data seed 23}} of 10 | {{out:decisions-that-change:training seeds where 3.5.0 has the lower loss, data seed 23}} of 10 |
| 37 | {{out:decisions-that-change:overruns on the list, release 3.4.1, data seed 37, training seeds 0 to 9}} | {{out:decisions-that-change:overruns on the list, release 3.5.0, data seed 37, training seeds 0 to 9}} | {{out:decisions-that-change:training seeds where 3.5.0 catches more, data seed 37}} / {{out:decisions-that-change:training seeds where 3.5.0 catches fewer, data seed 37}} of 10 | {{out:decisions-that-change:training seeds where 3.5.0 has the lower loss, data seed 37}} of 10 |

*Take the release.* With the same training seed on both sides, its list catches more overruns for most seeds on the first two sets, by {{out:decisions-that-change:difference of means, data seed 11, 3.5.0 minus 3.4.1}} and {{out:decisions-that-change:difference of means, data seed 23, 3.5.0 minus 3.4.1}} visits on average. On the third set the two are nearly even. Its loss is lower for most seeds on all three. That isn't proof that it's better: the two releases' ranges overlap on every set, and three invented sets can't settle it for real visits. But nothing here is a reason to stay, and staying wouldn't make the old list any less of a draw.

*Stop making the list from one fit.* Fixing the seed doesn't help. It makes the list repeat itself, and it's still one draw. Fit the model with several training seeds instead, average each visit's scores, and rank the visits by the average. To see what that buys, the next example makes two such lists on each release, from ten seeds each and with no seed in common.

[Example: average-the-scores](../examples/average-the-scores.py)

It buys a steadier list. Where a new seed changed about a third of a single fit's list, two averaged lists on the new release differ in {{out:average-the-scores:visits changed between its two averaged lists, release 3.5.0, data seed 11}} visits on the company's set, and in {{out:average-the-scores:visits changed between its two averaged lists, release 3.5.0, data seed 23}} and {{out:average-the-scores:visits changed between its two averaged lists, release 3.5.0, data seed 37}} on the others. Don't count on it to catch more. On the company's set those two lists hold {{out:average-the-scores:overruns on the averaged list, release 3.5.0, data seed 11, training seeds 0 to 9}} and {{out:average-the-scores:overruns on the averaged list, release 3.5.0, data seed 11, training seeds 10 to 19}} overruns, about what a single fit catches.

The price is ten fits in place of one. If one fit of yours takes hours, average three, and make two such lists to see how steady three are.

*Keep a baseline with a scale.* Store the averaged list, and beside it the number of visits by which two such lists differ on the same release. The next upgrade is read against that number. This one already shows why. Between averaged lists it changes {{out:average-the-scores:visits changed between releases, averaged lists, data seed 11, training seeds 0 to 9}}, {{out:average-the-scores:visits changed between releases, averaged lists, data seed 23, training seeds 0 to 9}} and {{out:average-the-scores:visits changed between releases, averaged lists, data seed 37, training seeds 0 to 9}} visits on the three sets, and on the last two that's more than the seeds change on either release. With less chance in the way, the effect of the new default comes into view.

A baseline made from one seed has no such scale, and it goes wrong in two ways. If a rewrite of the script changes the seed, a third of the list changes and a library gets the blame. And if the seed is kept, a change can look small enough to be chance when it can't be: with the same visits and the same seed, a change always has some other cause. So the scale says how large a move is, and never where it came from or whether it's good. For those, force the setting that you suspect, and count the overruns. When an upgrade moves the list, someone looks at the changed visits with that scale beside them before the list is used, and [chapter 10](#write-the-gate) makes that a rule.

Once the upgrade is merged, the second engineers go to the top 100 of the averaged list on 3.5.0. The visits that left the old list don't each need a defence, because one fit put them there and another might not have. What the company has lost is the belief that there was one right list. What it has in return is a list that moves less, and a number that says how much of the next move is chance.
