"""Writes the audit report as Markdown."""

from __future__ import annotations

from collections import Counter

from .rules import SEVERITIES, load, rules, sources

SHOWN_PER_RULE = 25
KIND = {
    "fault": "Fault: observed on the site.",
    "review": "Needs a person: this may be intended.",
    "choice": "Your choice: reported for information.",
}
LEVEL = {"official": "documented by the source", "judgment": "this project's judgment"}


def _links(names: list[str]) -> str:
    registry = sources()
    return "; ".join(f"[{registry[n]['title']}]({registry[n]['url']})" for n in names)


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|").replace("<", "&lt;")


def markdown(data: dict) -> str:
    registry = rules()
    findings = data["findings"]
    groups: dict[str, list[dict]] = {}
    for item in findings:
        groups.setdefault(item["rule"], []).append(item)
    out = [f"# SEO audit: {data['start']}", ""]
    problems = [f for f in findings if f["kind"] != "choice"]
    if problems:
        out.append(
            f"The audit found {len(problems)} problem(s) from {len({f['rule'] for f in problems})} rule(s)."
        )
    else:
        out.append("The audit found no problems with the rules it checks.")
    out.append(f"It read {data['pages_read']} page(s) and requested {data['urls_requested']} URL(s).")
    if not data["complete"]:
        out += [
            "",
            "**This crawl is partial.** Checks that need the whole site, such as orphan pages, were skipped.",
        ]
    out += ["", "| Severity | Findings |", "| --- | --- |"]
    counts = Counter(f["severity"] for f in findings)
    out += [f"| {s.capitalize()} | {counts[s]} |" for s in SEVERITIES]
    for number, (name, items) in enumerate(groups.items(), 1):
        rule = registry[name]
        out += [
            "",
            f"## {number}. {rule['name']}",
            "",
            f"**{rule['severity'].capitalize()}.** {KIND[rule['kind']]} Rule `{name}`.",
            "",
            f"- **Why it matters:** {rule['why']}",
            f"- **Fix:** {rule['fix']}",
            f"- **Check the fix:** {rule['verify']}",
            f"- **Source:** {_links(rule['sources'])} ({LEVEL[rule['level']]})",
            "",
            "| URL | Evidence |",
            "| --- | --- |",
        ]
        out += [f"| {_cell(i['url'])} | {_cell(i['evidence'])} |" for i in items[:SHOWN_PER_RULE]]
        if len(items) > SHOWN_PER_RULE:
            out += ["", f"{len(items) - SHOWN_PER_RULE} more are in the JSON report."]
    if data["unverified"] or data["sitemap_problems"]:
        out += ["", "## Could not be checked", ""]
        out += [f"- {_cell(u)}" for u in [*data["sitemap_problems"], *data["unverified"]]]
    out += ["", "## Not checked on purpose", ""]
    out += [f"- **{n['what']}:** {n['because']} {_links(n['sources'])}" for n in load()["not_checked"]]
    out += [
        "",
        "## Limits of this audit",
        "",
        "- It reads the HTML the server sends. Content added by scripts is not seen.",
        "- It does not measure speed or Core Web Vitals, and does not check links to other sites.",
        "- It cannot tell whether a page is indexed or how it ranks. Use Search Console for that.",
        "",
    ]
    return "\n".join(out)
