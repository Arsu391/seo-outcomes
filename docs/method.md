# How a change is measured

The tool asks one question: did the changed pages move differently from similar pages that were left alone?

```text
effect = (changed after / changed before) / (control after / control before)
```

An effect of 1.20 means the changed pages did 20% better than the control pages did. A season, a holiday or a Google update that moves both groups alike cancels out.

## Before you start

1. **Write the plan first.** Choose both groups and both periods before you look at results. `seo-outcomes new` records the date.
2. **Choose control pages that are alike:** same template, similar age, similar traffic, same kind of search.
3. **Keep the control pages unchanged** until the second period ends. Linking to them from the changed pages also counts as a change.
4. **Use whole weeks**, the same length each time. The default is 28 days.
5. **Skip some days after the change**, so Google can visit the pages again. The default is 7.
6. **Confirm the change is live** with `seo-outcomes check`.

## The likely range

Pages drift up and down for no visible reason. The tool measures how much the pages within each group differ from each other, and turns that into a 95% range for the effect:

- The variance of each group's ratio comes from the spread of its pages (the linearised variance of a ratio estimator).
- It is never allowed to be smaller than random counting alone would give.
- The range uses Student's t distribution with Welch's formula. The degrees of freedom depend on how evenly traffic is shared, so a group ruled by one page counts as about one page.

## The verdict

| Verdict | When |
| --- | --- |
| helped | The whole range is above no difference |
| hurt | The whole range is below no difference |
| no clear effect | The range includes no difference, and its top is at most twice its bottom |
| not enough data | The range is wider than that, a group has fewer than 5 pages, or a group has fewer than 30 clicks in a period |

The limits of 5 pages, 30 clicks and twice are this project's judgment.

## Test the control pages

Export one more period, from before the first one, and add `--earlier earlier.csv`. The tool then repeats the comparison at a time when nothing was changed. If the groups were already moving apart, the control pages are a poor match and you get a warning.

## How often it is wrong

`scripts/calibrate.py` invents sites where the true effect is known, and counts the verdicts. Each page has its own traffic level and random drift (about 35%), and both groups share a 15% seasonal rise. Each row is 400 trials. Clicks are the total for both groups in the first period.

| Clicks | Pages in each group | True effect | Helped | Hurt | No clear effect | Not enough data |
| --- | --- | --- | --- | --- | --- | --- |
| 300 | 20 | +0% | 2% | 2% | 4% | 92% |
| 300 | 20 | +25% | 15% | 0% | 4% | 80% |
| 300 | 20 | +50% | 41% | 0% | 2% | 56% |
| 300 | 20 | +100% | 84% | 0% | 0% | 16% |
| 1,000 | 20 | +0% | 3% | 3% | 46% | 48% |
| 1,000 | 20 | +25% | 26% | 0% | 36% | 38% |
| 1,000 | 20 | +50% | 62% | 0% | 13% | 25% |
| 1,000 | 20 | +100% | 95% | 0% | 0% | 4% |
| 10,000 | 20 | +0% | 3% | 2% | 66% | 28% |
| 10,000 | 20 | +25% | 34% | 0% | 44% | 22% |
| 10,000 | 20 | +50% | 72% | 0% | 16% | 12% |
| 10,000 | 20 | +100% | 98% | 0% | 0% | 2% |
| 10,000 | 100 | +0% | 2% | 4% | 94% | 1% |
| 10,000 | 100 | +25% | 74% | 0% | 26% | 0% |
| 10,000 | 100 | +50% | 100% | 0% | 0% | 0% |
| 10,000 | 100 | +100% | 100% | 0% | 0% | 0% |

Read it like this:

- **No real effect (+0%):** a false "helped" or "hurt" appears in about 4% to 6% of trials, close to the 5% a 95% range allows.
- **Real effects are often missed.** With 1,000 clicks and 20 pages in each group, a true 50% gain is confirmed about 6 times in 10.
- **More pages help more than more clicks.** At 10,000 clicks, going from 20 to 100 pages in each group raises the chance of confirming a 25% gain from 34% to 74%.

Real sites may drift more than these invented ones, so treat this as a guide.

## What a verdict does not say

- It does not prove the change was the cause. Something else may have touched only the changed pages.
- It does not say the same change would work on another site.
- About 1 in 20 changes that do nothing will look as if they helped or hurt. That is why single entries matter less than many.
- It covers clicks or impressions, not sales.
