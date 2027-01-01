# Security

Only the latest version receives fixes.

Please report a weakness in private: open the **Security** tab of this repository and choose **Report a vulnerability**. Do not open a public issue for it.

Useful things to know when looking for weaknesses:

- The crawler reads pages from the site you name, and treats everything it reads as untrusted.
- It requests only `http` and `https` addresses, stays on one site, and limits redirects, response size and sitemap count.
- Sitemaps with a document type or entity declaration are refused.
- It runs no scripts from the pages it reads.
- It is meant for your own computer. Do not offer it as a public web service without adding protection against requests to internal addresses.
