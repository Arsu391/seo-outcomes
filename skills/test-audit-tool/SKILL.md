---
name: test-audit-tool
description: Measures how accurate an SEO audit tool is, using test sites with planted faults and correct setups. Use when asked to compare SEO audit tools or to check whether a tool's warnings can be trusted.
license: MIT
compatibility: Needs Python 3.11 or later, the seo-outcomes package, and the tool to be tested on the same computer.
---

# Test an audit tool

## Steps

1. Run `seo-outcomes bench serve --port 8800` in the background. It prints one address for each test site.
2. Crawl every address with the tool being tested. Record its version and settings. If it refuses local addresses, look for a setting that allows them.
3. Convert its findings to a JSON list of `{"site", "rule", "url"}`. Keep the tool's own rule names.
4. Write a second JSON object that maps those names to the names from `seo-outcomes rules`. Map a name only when both mean the same fault. Leave the others out.
5. Run `seo-outcomes bench score findings.json --names names.json`.
6. Stop the server.

## Report

- Planted faults found, out of the total.
- Correct setups wrongly flagged, out of the total, with the reason each is correct.
- Faults the tool never claimed to check, listed apart from the ones it missed.
- The tool's version, its settings and the date.

## Rules

- Do not change the test sites or the answer key to suit a tool.
- Do not rank tools on a small difference. There are only 20 faults.
- Say that the test sites were written by the makers of `seo-outcomes`, and that results on real sites may differ.
- Do not run a tool you do not trust. Ask before installing anything.
