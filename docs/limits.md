# Limits

## The audit

- It reads the HTML the server sends. Links, titles and text added by scripts are not seen, so a site built in the browser will look emptier than it is.
- It does not measure speed or Core Web Vitals. Use PageSpeed Insights, and the Core Web Vitals report in Search Console for real visitors.
- It does not check links to other sites.
- It cannot see indexing, rankings or traffic. Search Console can.
- It checks that JSON-LD can be read. It does not check whether the properties are right for a rich result.
- It requests up to 200 URLs unless you raise the limit. Checks that need the whole site are skipped when a crawl is partial.
- It has been run on one whole real site, with 57 pages. It reported no problems, and a separate check with other code agreed. That shows no false alarms there. It does not show how well it finds real faults, because that site had none of the faults it looks for.

## AI search

- The audit reports whether robots.txt blocks the search bots of OpenAI, Anthropic and Perplexity. It cannot tell whether any of them cite you.
- There is no GEO or AEO score. We found no source that shows such a number predicts citations.
- Google and Bing report AI visibility in their own webmaster tools. Measuring with those exports is planned and not yet tested.

## The outcomes log

- Small sites often end as "not enough data". [The method page](method.md) shows how often.
- People choose what to submit. Entries planned before the result are marked apart from ones looked up afterwards.
- Labels can hide who a site belongs to, so readers cannot always check an entry.
