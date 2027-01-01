# The benchmark

The benchmark is four small invented websites with an answer key. It counts three things:

- planted faults found
- planted faults missed
- false alarms, including correct setups that were flagged

| Site | What it holds |
| --- | --- |
| workshop | A shop blog with 15 planted faults, next to correct setups that look suspicious |
| softshop | Wrong server settings: soft 404, redirect loop, blocked sitemap page, blocked AI search bots |
| tidy | A correct site. Anything reported as a fault is a false alarm |
| down | robots.txt returns a server error |

There are 20 planted faults and 13 correct setups. The full list is in [benchsites.py](../src/seo_outcomes/benchsites.py).

## Test another tool

1. Serve the sites on your computer:

   ```bash
   seo-outcomes bench serve --port 8800
   ```

2. Crawl each address with the tool you want to test. Some tools refuse local addresses, and have a setting to allow them.
3. Write its findings as a JSON list:

   ```json
   [
     {"site": "workshop", "rule": "404-link", "url": "http://127.0.0.1:8800/missing/"},
     {"site": "workshop", "rule": "two-h1", "url": "http://127.0.0.1:8800/blog/files/"}
   ]
   ```

4. Map the tool's names to the names used here. `seo-outcomes rules` lists them. The answer key also knows `multiple-h1`, `thin-content` and `llms-txt-missing`.

   ```json
   {"404-link": "broken-link", "two-h1": "multiple-h1"}
   ```

5. Score it:

   ```bash
   seo-outcomes bench score findings.json --names names.json
   ```

Findings about things the answer key does not cover are counted apart and never held against the tool.

## Be fair when you publish a score

- Give the tool's version, its settings and the date.
- Publish the findings and the name map, so others can check your matching.
- Say which faults the tool never claimed to check.
- Say if you work for the maker of a tool in the test. This project's own score has that conflict: the same person made the audit and the test.

## Why a perfect score is not proof

These sites are small and were written by the maker of the audit. The test suite breaks the audit on purpose in three ways and confirms that the score drops, so the benchmark does react to mistakes. It still says nothing about faults nobody thought to plant.
