# Audit rules and sources

This page is generated from `src/seo_outcomes/data/rules.toml`.

**Official** means a search engine or standards body documents the behaviour. **Judgment** means the fact is observed, and calling it a problem is our view. Severity is always our judgment.

| Rule | What it finds | Severity | Kind | Basis | Source |
| --- | --- | --- | --- | --- | --- |
| `robots-unavailable` | robots.txt cannot be read | critical | Fault | official | [How Google interprets the robots.txt specification](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt) |
| `broken-link` | Internal link to a broken page | high | Fault | official | [How HTTP status codes, and network and DNS errors affect Google Search](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) |
| `redirect-loop` | Redirects that never finish | high | Fault | official | [How HTTP status codes, and network and DNS errors affect Google Search](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) |
| `canonical-target-error` | Canonical points to a page that does not work | high | Fault | official | [How to specify a canonical URL](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls), [How HTTP status codes, and network and DNS errors affect Google Search](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) |
| `noindex-in-sitemap` | Page is in the sitemap and also noindexed | high | Needs a person | official | [Robots meta tag, data-nosnippet, and X-Robots-Tag specifications](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag), [Build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) |
| `canonical-conflict` | Page names more than one canonical | medium | Fault | official | [How to specify a canonical URL](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) |
| `sitemap-url-error` | Sitemap lists a URL that is broken or redirects | medium | Fault | official | [Build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap), [How HTTP status codes, and network and DNS errors affect Google Search](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) |
| `sitemap-url-blocked` | Sitemap lists a URL that robots.txt blocks | medium | Needs a person | official | [Build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap), [Introduction to robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/intro) |
| `orphan-page` | Sitemap page with no internal link | medium | Needs a person | official | [SEO link best practices for Google](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) |
| `title-missing` | Page without a title | medium | Fault | official | [Influencing your title links in search results](https://developers.google.com/search/docs/appearance/title-link) |
| `title-duplicate` | Pages that share one title | medium | Needs a person | official | [Influencing your title links in search results](https://developers.google.com/search/docs/appearance/title-link) |
| `jsonld-invalid` | Structured data that cannot be read | medium | Fault | official | [General structured data guidelines](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) |
| `resources-blocked` | robots.txt blocks a style or script file | medium | Needs a person | official | [Introduction to robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/intro) |
| `soft-404` | Missing pages do not return an error | medium | Fault | official | [How HTTP status codes, and network and DNS errors affect Google Search](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) |
| `redirect-chain` | Internal link goes through several redirects | low | Fault | judgment | [How HTTP status codes, and network and DNS errors affect Google Search](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) |
| `image-alt-missing` | Images without an alt attribute | low | Fault | official | [Decorative Images](https://www.w3.org/WAI/tutorials/images/decorative/), [Image SEO best practices](https://developers.google.com/search/docs/appearance/google-images) |
| `ai-search-bot-blocked` | AI search crawler is blocked | info | Your choice | official | [Overview of OpenAI Crawlers](https://developers.openai.com/api/docs/bots), [Does Anthropic crawl data from the web, and how can site owners block the crawler?](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler), [Perplexity Crawlers](https://docs.perplexity.ai/guides/bots) |

## Not checked on purpose

- **More than one H1, or heading order:** Google says there is no ideal number of headings and their order does not matter to Search. ([SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide))
- **Low word count:** Google says length alone does not affect ranking and there is no magic word count. ([SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide))
- **Missing llms.txt:** Google Search does not use it. You can publish one for other services. ([Optimizing your website for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide))
- **Title length:** Google sets no limit. Long titles can be cut off on screen. ([Influencing your title links in search results](https://developers.google.com/search/docs/appearance/title-link))
- **Missing meta keywords:** Google Search does not use the tag. ([SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide))
- **An E-E-A-T score:** Google says E-E-A-T is not a ranking factor, so a number would claim more than anyone knows. ([SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide))

## Sources

| Source | Publisher | Last checked | What to keep in mind |
| --- | --- | --- | --- |
| [Robots meta tag, data-nosnippet, and X-Robots-Tag specifications](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag) | Google Search Central | 2027-01-01 | Describes Google. Other search engines may support fewer directives. |
| [Build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) | Google Search Central | 2027-01-01 | Listing a URL is a weak hint and does not guarantee crawling or indexing. |
| [How HTTP status codes, and network and DNS errors affect Google Search](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) | Google Search Central | 2027-01-01 | Google follows up to 10 redirect hops, so a short chain is untidy and not fatal. |
| [How to specify a canonical URL](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) | Google Search Central | 2027-01-01 | A canonical is a strong hint. Google can choose another URL. |
| [Influencing your title links in search results](https://developers.google.com/search/docs/appearance/title-link) | Google Search Central | 2027-01-01 | Google sets no length limit for title elements, so this project does not check length. |
| [How Google interprets the robots.txt specification](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt) | Google Search Central | 2027-01-01 | Long outages are handled differently from short ones. |
| [Introduction to robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/intro) | Google Search Central | 2027-01-01 | Blocking unimportant resources is fine. Only a rendering test shows whether a file matters. |
| [SEO link best practices for Google](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) | Google Search Central | 2027-01-01 | Applies to pages you care about. Some pages are left unlinked on purpose. |
| [General structured data guidelines](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) | Google Search Central | 2027-01-01 | Valid markup does not guarantee a rich result. |
| [Image SEO best practices](https://developers.google.com/search/docs/appearance/google-images) | Google Search Central | 2027-01-01 | Does not cover decorative images. See the W3C source. |
| [Decorative Images](https://www.w3.org/WAI/tutorials/images/decorative/) | W3C Web Accessibility Initiative | 2027-01-01 | Accessibility guidance. It makes no claim about rankings. |
| [Overview of OpenAI Crawlers](https://developers.openai.com/api/docs/bots) | OpenAI | 2027-01-01 | Allowing the bot makes a page eligible. It does not promise a citation. |
| [Does Anthropic crawl data from the web, and how can site owners block the crawler?](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) | Anthropic | 2027-01-01 | Allowing the bot makes a page eligible. It does not promise a citation. |
| [Perplexity Crawlers](https://docs.perplexity.ai/guides/bots) | Perplexity | 2027-01-01 | Allowing the bot makes a page eligible. It does not promise a citation. |
| [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) | Google Search Central | 2027-01-01 | Describes Google Search only. |
| [Optimizing your website for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) | Google Search Central | 2027-01-01 | Describes Google Search. Other AI services may read files that Google ignores. |
