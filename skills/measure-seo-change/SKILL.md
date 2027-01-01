---
name: measure-seo-change
description: Plans and measures whether an SEO change worked, by comparing changed pages with similar unchanged pages in Search Console exports. Use when asked if an SEO fix, title rewrite, content update or internal linking helped, or before such a change is made.
license: MIT
compatibility: Needs Python 3.11 or later, the seo-outcomes package and page exports from Google Search Console.
---

# Measure an SEO change

Find out first whether the change has been made. That decides which path to follow.

## Before the change

1. Agree on the pages to change, and on similar pages to leave alone: same template, age and traffic. Aim for 20 or more in each group. Fewer than 5 cannot be measured.
2. Run `seo-outcomes new <id> --type <type> --date <day it goes live>`. `seo-outcomes types` lists the types.
3. Fill in every empty field. Ask the person for facts you do not have. Do not guess them.
4. Give the person the dates of both periods, and say that the control pages must stay unchanged until the second one ends.

## After it goes live

Run `seo-outcomes check <url>` on a few changed pages. Add `--title`, `--canonical` or `--indexable` to test for the expected state.

## When the second period has ended

1. Ask for the Search Console Pages export for each period, as two separate CSV files. A comparison export will be refused. An earlier third period is useful for `--earlier`.
2. Run:

   ```bash
   seo-outcomes measure entries/<id>.toml --before before.csv --after after.csv --changed changed.txt --control control.txt --write
   ```

3. Explain the verdict, the effect and the likely range in plain words. Include every note and warning.

If the change was made long ago, add `--retrospective` to `new`, and say that this is weaker evidence.

## Explain the verdict

| Verdict | Say |
| --- | --- |
| helped or hurt | The changed pages moved differently, by about this much. Other causes are still possible |
| no clear effect | The data fits no effect. A small one may exist |
| not enough data | This test cannot answer the question. Say what would help: more pages or a longer period |

## Rules

- Never change the groups, dates or metric after seeing the result.
- Never report only the rise in the changed pages. Always compare with the control pages.
- Keep exports and page lists out of the repository, in `private/`.
- Before publishing, run `seo-outcomes validate --publish entries`, and ask the person to confirm they have the right to share it. Only they can set `cleared = true`.
