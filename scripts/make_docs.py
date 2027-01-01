"""Writes docs/rules.md from data/rules.toml. Use --check to confirm it is up to date."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seo_outcomes.rules import load  # noqa: E402

KIND = {"fault": "Fault", "review": "Needs a person", "choice": "Your choice"}


def build() -> str:
    data = load()
    sources = data["sources"]

    def cite(names):
        return ", ".join(f"[{sources[n]['title']}]({sources[n]['url']})" for n in names)

    out = [
        "# Audit rules and sources",
        "",
        "This page is generated from `src/seo_outcomes/data/rules.toml`.",
        "",
        "**Official** means a search engine or standards body documents the behaviour. "
        "**Judgment** means the fact is observed, and calling it a problem is our view. "
        "Severity is always our judgment.",
        "",
        "| Rule | What it finds | Severity | Kind | Basis | Source |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for name, rule in data["rules"].items():
        cells = [f"`{name}`", rule["name"], rule["severity"], KIND[rule["kind"]], rule["level"]]
        out.append(f"| {' | '.join(cells)} | {cite(rule['sources'])} |")
    out += ["", "## Not checked on purpose", ""]
    out += [f"- **{n['what']}:** {n['because']} ({cite(n['sources'])})" for n in data["not_checked"]]
    out += [
        "",
        "## Sources",
        "",
        "| Source | Publisher | Last checked | What to keep in mind |",
        "| --- | --- | --- | --- |",
    ]
    for source in sources.values():
        link = f"[{source['title']}]({source['url']})"
        out.append(f"| {link} | {source['publisher']} | {source['checked']} | {source['limits']} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    target = ROOT / "docs/rules.md"
    if "--check" in sys.argv:
        if target.read_text("utf-8") != build():
            sys.exit("docs/rules.md is out of date. Run: python scripts/make_docs.py")
    else:
        target.write_text(build(), "utf-8")
