# Contributing

There are four ways to help. Only two of them need code.

New here? Start with a [good first issue](https://github.com/Arsu391/seo-outcomes/labels/good%20first%20issue). [MAINTAINING.md](MAINTAINING.md) says how contributions are reviewed and how long a reply may take.

## Add a measured change

1. Start an entry **before** you know the result:

   ```bash
   seo-outcomes new 2027-02-site-a-titles --type title-rewrite --date 2027-02-01
   ```

2. Fill in the plan: which pages changed, which were left alone, and why they are alike.
3. After the second period ends, export both periods from Search Console into `private/`.
4. Measure, and save the result whatever it says:

   ```bash
   seo-outcomes measure entries/2027-02-site-a-titles.toml --before private/before.csv --after private/after.csv --changed private/changed.txt --control private/control.txt --write
   ```

5. Check it, update the table and open a pull request:

   ```bash
   seo-outcomes validate --publish entries
   seo-outcomes summary --write
   ```

If you already know the result, use `--retrospective`. Those entries are welcome and are marked as such.

Rules for entries:

- Publish only results you have the right to share. See [privacy](docs/privacy.md).
- List everything else that changed in the same weeks.
- Do not drop an entry because its result is dull or bad.
- Say so if you sell the tactic or tool that the entry tests.

## Correct a source

Rules and their sources are in `src/seo_outcomes/data/rules.toml`. If a source has changed, update the text and the `checked` date, and link the page in your pull request. Summaries must be in your own words.

## Add or change an audit rule

A new rule needs all of these:

- a source, or `level = "judgment"` if the problem is our opinion
- a planted fault in `benchsites.py`
- a correct setup that looks similar, so false alarms would show
- a fix, and a way to check the fix

Warnings about things that official sources say do not matter will be declined.

## Report a mistake

A false alarm is as useful as a missed fault. Include the HTML, header or robots.txt lines that caused it, with private details removed.

## Set up

```bash
git clone https://github.com/Arsu391/seo-outcomes
cd seo-outcomes
pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest
python scripts/make_docs.py
python scripts/check_links.py
```

The tool itself uses only the Python standard library. Please keep it that way.

You may use AI tools. You are responsible for what you submit, and for having run it.
