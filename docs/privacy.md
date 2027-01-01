# Privacy

The tool sends nothing to its makers. It makes requests only to the site you name, and reads files on your computer.

## What an entry makes public

| Public | Kept on your computer |
| --- | --- |
| The kind of change, and when it was made | Page addresses |
| How many pages were in each group | Clicks and impressions for each page |
| The effect as a percentage, with its range | Exact totals. Only a range such as "under 1,000" is saved |
| A neutral label such as "Site A" | The site's name, unless its owner agrees |

Keep exports in a folder named `private/`. Git ignores it.

`seo-outcomes validate --publish entries` looks for email addresses, phone numbers and web addresses. It cannot catch everything, so read the entry yourself before you share it.

## Before you publish

- Make sure you have the right to share the result. If the site is not yours, ask its owner.
- Set `cleared = true` only after that.
- Check that the summary does not give the site away.
