# How this project is maintained

One person maintains this project in his spare time: [Muhammad Arslan Ashraf](https://github.com/Arsu391), with help from an AI assistant. This page says what you can expect, and what is done to keep the results honest. It is a plan, not a promise.

## Replies

The aim is to answer issues and pull requests within 14 days. When time is short, this is the order:

1. Weaknesses reported through the [security policy](SECURITY.md)
2. Wrong findings, because they cost people time on their own sites
3. Sources that have changed
4. Entries for the outcomes log
5. New features

## Regular work

| When | What |
| --- | --- |
| Every month | Review open issues and the update requests from Dependabot |
| Every 3 months | Open every source in `rules.toml` again, correct its summary, and update its `checked` date |
| After a big change to Google's documentation | Check the rules that rely on the changed page |
| After every new entry | Run `seo-outcomes summary --write` |

If a source no longer supports a rule, the rule is corrected, marked as a judgment or removed. The changelog says which.

## Reviewing an entry

An entry is accepted when all of these are true:

- `seo-outcomes validate --publish entries` passes, and a person has read it for private details.
- The contributor has the right to publish it.
- The changed pages and the control pages are described well enough to judge whether they are alike.
- Other changes in the same weeks are listed.
- The measuring window was set before the result was known, or the entry is marked as retrospective.

The result itself is never a reason to refuse an entry. A change that did nothing, or did harm, is as welcome as one that helped.

An entry with a mistake is corrected in the open, with a line in the changelog. An entry is removed only if it should not have been public, or if its data cannot be trusted.

## Reviewing a rule or a tool score

- The requirements for a rule are in [CONTRIBUTING.md](CONTRIBUTING.md#add-or-change-an-audit-rule).
- The benchmark is never changed to improve a score, including this project's own.
- A score for another tool needs its version, settings, date, findings and name map. The maker of the tool may reply, and the reply is linked next to the score.

## Making a release

1. Check that the automatic tests pass on `main`.
2. Set the version in `pyproject.toml`, `src/seo_outcomes/__init__.py` and `CITATION.cff`, and the date in `CITATION.cff`.
3. Move the lines under "Unreleased" in the [changelog](CHANGELOG.md) to the new version.
4. Publish a GitHub release. Its notes include the known limits.
5. Install that release in a clean environment and run `seo-outcomes bench run`.

A release is made when there is something worth releasing, not on a fixed date.

## If maintenance stops

The README will say so at the top, and the repository will be archived so that nobody waits for a reply. The licences allow anyone to carry on with a copy.
