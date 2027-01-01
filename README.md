# seo-outcomes

Find technical SEO problems, check how accurate the finder is, and measure whether the fix worked.

Most SEO tools stop at a list of warnings. This project covers what comes before and after that list:

| Step | Question | Command |
| --- | --- | --- |
| Audit | What is wrong on this site, and who says so? | `seo-outcomes audit` |
| Benchmark | Does the audit tool find real faults, and leave correct setups alone? | `seo-outcomes bench` |
| Outcome | Did the change do anything, compared with similar pages left alone? | `seo-outcomes measure` |

It is for SEO specialists, site owners and developers who want evidence they can show. It runs on your computer, needs no account or API key, and has no dependencies beyond Python.

**Status: version 0.1, early.** All three commands work and are tested on invented sites and data. The audit has been run on [one whole real site](docs/limits.md) so far. The [outcomes log](entries/README.md) has no entries yet.

## Install

You need Python 3.11 or later.

```bash
pip install git+https://github.com/Arsu391/seo-outcomes
```

## Audit a site

```bash
seo-outcomes audit https://example.com --max-pages 100
```

This writes `report.md` for people and `report.json` for programs. Only audit sites you own or have permission to test. The crawler obeys robots.txt and waits between requests.

Each finding carries its evidence, a fix, a way to check the fix, and a link to the source behind the rule. Findings are marked as a **fault**, as something that **needs a person**, or as **your choice**. There is no overall score, because no source supports one.

Some common warnings are left out on purpose, such as more than one H1, low word count and a missing llms.txt. Google says these do not matter to Search. See [the rules and their sources](docs/rules.md).

## Test an audit tool

```bash
seo-outcomes bench run
```

```text
Planted faults found: 20 of 20
Correct setups wrongly flagged: 0 of 13
Other false alarms: 0
```

That is this tool tested on its own sites, so it guards against mistakes in later versions. It does not prove accuracy on real sites. The same test sites and answer key work for any other tool: see [the benchmark](docs/benchmark.md).

## Measure a change

Choose the pages you changed and similar pages you left alone. Export the Pages table from Search Console for an equal period before and after, then compare:

```bash
seo-outcomes measure --before before.csv --after after.csv --changed changed.txt --control control.txt
```

Try it on the invented example in this repository:

```bash
cd examples/title-rewrite
seo-outcomes measure --before before.csv --after after.csv --changed changed.txt --control control.txt
```

```text
Metric: clicks
Changed pages: 12 pages, 1318 to 2031
Control pages: 12 pages, 1130 to 1480
Effect against control: +18% (likely range -7% to +49%)
Verdict: no clear effect. The likely range includes no difference.
```

A plain before-and-after would report a 54% win. The control pages show that much of the rise happened without the change. See [the method and how often it is wrong](docs/method.md).

To keep a record, start an entry before you know the result:

```bash
seo-outcomes new 2027-02-title-rewrite --type title-rewrite --date 2027-02-01
```

Fill in the file it creates, then run `seo-outcomes validate entries` to check it.

## How it fits together

```mermaid
flowchart LR
    A[Audit<br>finds a problem] --> F[You fix it]
    F --> C[check<br>confirms it is live]
    C --> M[measure<br>against control pages]
    M --> E[Entry<br>whatever the result]
    B[Benchmark<br>tests the audit] -.-> A
```

## Use it with an AI agent

The [skills](skills) folder holds three skills in the open [Agent Skills](https://agentskills.io) format, which Claude, Codex, Cursor, GitHub Copilot and others can read. Copy the folders you want into the place your agent looks for skills. They have not yet been tested in every one of those agents.

## Documentation

- [Rules and sources](docs/rules.md)
- [Method, and how often it is wrong](docs/method.md)
- [Benchmark](docs/benchmark.md)
- [Limits](docs/limits.md)
- [Privacy](docs/privacy.md)
- [Roadmap](ROADMAP.md), [changelog](CHANGELOG.md) and [how the project is maintained](MAINTAINING.md)

## Contribute

You do not need to write code. A measured change is the most useful thing you can add, and a change that did nothing counts as much as one that worked. Start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Code is under the [MIT licence](LICENSE). Entries in `entries/` are under [CC BY 4.0](entries/LICENSE.md).

Made by [Muhammad Arslan Ashraf](https://github.com/Arsu391), an SEO specialist, with help from Claude, an AI assistant, in writing the code and documentation.
