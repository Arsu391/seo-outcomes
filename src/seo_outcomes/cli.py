"""Command line for seo-outcomes."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__, bench, entry, measure
from .audit import report_data
from .crawl import crawl_site
from .fetch import AGENT_TOKEN, Fetcher, clean_url, origin
from .page import header_noindex, parse_page
from .report import markdown
from .robots import Robots
from .rules import SEVERITIES, change_types, rules


def _show(text: str = "") -> None:
    print(text)


def cmd_audit(args) -> int:
    crawl = crawl_site(args.url, args.max_pages, args.delay)
    data = report_data(crawl)
    folder = Path(args.out or f"audit-{urlsplit(crawl.site).netloc.replace(':', '-')}")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "report.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")
    (folder / "report.md").write_text(markdown(data), "utf-8")
    counts = {s: sum(f["severity"] == s for f in data["findings"]) for s in SEVERITIES}
    _show(
        f"Read {data['pages_read']} page(s) of {crawl.site}"
        + ("" if data["complete"] else " (partial crawl)")
    )
    _show(", ".join(f"{s}: {n}" for s, n in counts.items()))
    _show(f"Report: {folder / 'report.md'}")
    if args.fail_on:
        return int(any(counts[s] for s in SEVERITIES[: SEVERITIES.index(args.fail_on) + 1]))
    return 0


def _print_score(result: dict) -> None:
    _show(f"Planted faults found: {result['found']} of {result['faults']}")
    _show(f"Correct setups wrongly flagged: {result['correct_setups_flagged']} of {result['correct_setups']}")
    _show(f"Other false alarms: {len(result['false_alarms']) - result['correct_setups_flagged']}")
    if result["outside"]:
        _show(f"Findings outside the answer key, not scored: {result['outside']}")
    for site, rule, path in result["missed"]:
        _show(f"  missed       {site} {rule} {path}")
    for site, rule, path, why in result["false_alarms"]:
        _show(f"  false alarm  {site} {rule} {path}  ({why})")


def cmd_bench_run(args) -> int:
    result = bench.score(bench.run_own_audit())
    _show(json.dumps(result, indent=2)) if args.json else _print_score(result)
    return int(bool(result["missed"] or result["false_alarms"]))


def cmd_bench_serve(args) -> int:
    with bench.serve(args.port) as addresses:
        for name, address in addresses.items():
            _show(f"{name:<10} {address}")
        _show("Point your tool at each address. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            return 0


def cmd_bench_score(args) -> int:
    findings = json.loads(Path(args.findings).read_text("utf-8"))
    names = json.loads(Path(args.names).read_text("utf-8")) if args.names else None
    try:
        result = bench.score(findings, names)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(
            f"{args.findings}: expected a list of objects with site, rule and url ({exc})"
        ) from None
    _show(json.dumps(result, indent=2)) if args.json else _print_score(result)
    return 0


def cmd_check(args) -> int:
    """Confirms that a change is live on one page."""
    url = clean_url(args.url)
    if url is None:
        raise ValueError(f"Not a web address: {args.url}")
    fetcher = Fetcher(0.5)
    reply = fetcher.visit(f"{origin(url)}/robots.txt").final
    robots = Robots(reply.body.decode("utf-8", "replace"), reply.status)
    if robots.unavailable:
        raise ValueError("robots.txt could not be read, so the page was not requested.")
    if not robots.allowed(AGENT_TOKEN, url):
        raise ValueError("robots.txt does not let this tool read the page.")
    visit = fetcher.visit(url)
    final = visit.final
    page = parse_page(final) if final.status == 200 and final.is_html else None
    noindex = page.noindex if page else "X-Robots-Tag header" if header_noindex(final) else ""
    facts = [
        ("Status", str(final.status or final.error)),
        ("Redirects", str(visit.redirects) + (f", ends at {final.url}" if visit.redirects else "")),
        ("Google may crawl it", "yes" if robots.allowed("Googlebot", url) else "no, blocked by robots.txt"),
        ("noindex", noindex or "no"),
        ("Canonical", ", ".join(page.canonicals) or "none" if page else "not read"),
        ("Title", page.title or "none" if page else "not read"),
    ]
    for name, value in facts:
        _show(f"{name:<20} {value}")
    failed = []
    if final.status != 200:
        failed.append("the page does not return 200")
    if args.title is not None and (page is None or page.title != " ".join(args.title.split())):
        failed.append("the title is different")
    if args.canonical and (page is None or page.canonicals != [clean_url(args.canonical)]):
        failed.append("the canonical is different")
    if args.indexable and (noindex or not robots.allowed("Googlebot", url)):
        failed.append("the page cannot be indexed")
    for item in failed:
        _show(f"Not as expected: {item}")
    return int(bool(failed))


def cmd_types(args) -> int:
    for name, info in change_types().items():
        _show(f"{name:<24} {info['name']}. {info['position']}")
    return 0


def cmd_rules(args) -> int:
    for name, info in rules().items():
        _show(f"{info['severity']:<9} {name:<24} {info['name']}")
    return 0


def cmd_new(args) -> int:
    path = Path(args.dir) / f"{args.id}.toml"
    text = entry.new_entry(
        args.id,
        args.type,
        args.date,
        "retrospective" if args.retrospective else "planned",
        args.days,
        args.lag,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "x", encoding="utf-8") as handle:
            handle.write(text)
    except FileExistsError:
        raise ValueError(f"{path} already exists") from None
    _show(f"Created {path}. Fill in the empty fields before the second period starts.")
    return 0


def cmd_measure(args) -> int:
    path = Path(args.entry) if args.entry else None
    record = entry.load_entry(path) if path else None
    if record is not None:
        bad = [p for p in entry.problems(record, path.name) if "needs a [result]" not in p]
        if bad:
            raise ValueError(f"{path} has problems:\n  " + "\n  ".join(bad))
        if args.write and "result" in record:
            raise ValueError(f"{path} already has a [result]. Remove it first if you need to measure again.")
        if args.write and record["plan"]["after"][1] >= date.today():
            raise ValueError("The second period has not finished yet.")
        metric = record["plan"]["metric"]
    else:
        metric = args.metric
    changed, control = measure.read_urls(args.changed), measure.read_urls(args.control)
    before, rows_before = measure.read_export(args.before, metric)
    after, rows_after = measure.read_export(args.after, metric)
    result = measure.compare(changed, control, before, after)

    moved = None
    if args.earlier:
        earlier, _ = measure.read_export(args.earlier, metric)
        past = measure.compare(changed, control, earlier, before)
        moved = past["verdict"] in ("helped", "hurt")
    _show(f"Metric: {metric}")
    for label, key in (("Changed pages", "changed"), ("Control pages", "control")):
        first, second = result[f"{key}_before"], result[f"{key}_after"]
        _show(f"{label}: {result[f'pages_{key}']} pages, {first:g} to {second:g}")
    if result["effect"] is not None:
        _show(
            f"Effect against control: {measure.percent(result['effect'])} "
            f"(likely range {measure.percent(result['low'])} to {measure.percent(result['high'])})"
        )
    _show(f"Verdict: {result['verdict']}. {result['reason']}")
    for note in measure.warnings_for(
        {args.before: rows_before, args.after: rows_after}, changed + control, [before, after]
    ):
        _show(f"Note: {note}")
    if moved:
        _show(
            "Warning: the two groups were already moving apart before the change. Do not trust the verdict."
        )
    if args.write:
        if path is None:
            raise ValueError("--write needs an entry file")
        text = re.sub(
            r'(?m)^status(\s*)=(\s*)"planned"', r'status\1=\2"measured"', path.read_text("utf-8"), count=1
        )
        path.write_text(text.rstrip("\n") + "\n" + entry.result_block(result, date.today(), moved), "utf-8")
        _show(f"Saved the result in {path}")
    return 0


def _entry_files(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for item in map(Path, paths):
        if item.is_dir():
            files += sorted(item.glob("*.toml"))
        elif item.is_file():
            files.append(item)
        else:
            raise ValueError(f"{item} does not exist")
    return files


def cmd_validate(args) -> int:
    files = _entry_files(args.paths)
    failed = 0
    for path in files:
        bad = entry.problems(entry.load_entry(path), path.name, args.publish)
        failed += bool(bad)
        _show(f"{'FAIL' if bad else 'ok  '} {path}")
        for item in bad:
            _show(f"       {item}")
    _show(f"{len(files)} checked, {failed} with problems")
    return int(bool(failed))


def cmd_summary(args) -> int:
    folder = Path(args.dir)
    records = []
    for path in _entry_files([args.dir]):
        record = entry.load_entry(path)
        if entry.problems(record, path.name):
            raise ValueError(f"{path} has problems. Run: seo-outcomes validate {args.dir}")
        records.append(record)
    table = entry.summary(records)
    if args.write:
        entry.write_summary(folder / "README.md", table)
        _show(f"Updated {folder / 'README.md'}")
    else:
        _show(table)
    return 0


def _whole(low: int):
    def parse(text: str) -> int:
        value = int(text)
        if value < low:
            raise argparse.ArgumentTypeError(f"must be {low} or more")
        return value

    return parse


def _seconds(text: str) -> float:
    value = float(text)
    if not 0.2 <= value <= 60:
        raise argparse.ArgumentTypeError("must be between 0.2 and 60")
    return value


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="seo-outcomes", description=__doc__)
    top.add_argument("--version", action="version", version=__version__)
    commands = top.add_subparsers(dest="command", required=True)

    def add(where, name: str, run, text: str) -> argparse.ArgumentParser:
        sub = where.add_parser(name, help=text, description=text)
        sub.set_defaults(run=run)
        return sub

    p = add(commands, "audit", cmd_audit, "Crawl a site and report technical SEO problems")
    p.add_argument("url")
    p.add_argument(
        "--max-pages", type=_whole(1), default=200, metavar="N", help="URLs to request (default 200)"
    )
    p.add_argument(
        "--delay", type=_seconds, default=0.5, metavar="S", help="seconds between requests (default 0.5)"
    )
    p.add_argument("--out", metavar="DIR", help="folder for the report")
    p.add_argument("--fail-on", choices=SEVERITIES, help="exit with 1 when a finding is this severe or worse")

    b = commands.add_parser("bench", help="Test how accurate an audit tool is")
    tests = b.add_subparsers(dest="bench_command", required=True)
    p = add(tests, "run", cmd_bench_run, "Score this tool's own audit on the test sites")
    p.add_argument("--json", action="store_true")
    p = add(tests, "serve", cmd_bench_serve, "Serve the test sites on this computer for another tool")
    p.add_argument("--port", type=_whole(1024), default=8800, help="first port to use (default 8800)")
    p = add(tests, "score", cmd_bench_score, "Score another tool's findings")
    p.add_argument("findings", help="JSON list of {site, rule, url}")
    p.add_argument("--names", help="JSON object that maps the tool's rule names to the names used here")
    p.add_argument("--json", action="store_true")

    p = add(commands, "check", cmd_check, "Confirm that a change is live on one page")
    p.add_argument("url")
    p.add_argument("--title", help="expected title")
    p.add_argument("--canonical", help="expected canonical URL")
    p.add_argument("--indexable", action="store_true", help="expect no noindex and no robots.txt block")

    p = add(commands, "new", cmd_new, "Start an entry for a change")
    p.add_argument("id")
    p.add_argument("--type", required=True, metavar="TYPE", help="see: seo-outcomes types")
    p.add_argument("--date", type=date.fromisoformat, default=date.today(), help="day the change goes live")
    p.add_argument("--days", type=_whole(7), default=28, help="length of each period (default 28)")
    p.add_argument("--lag", type=_whole(0), default=7, help="days to skip after the change (default 7)")
    p.add_argument(
        "--retrospective", action="store_true", help="the change was made before pages were chosen"
    )
    p.add_argument("--dir", default="entries")

    p = add(commands, "measure", cmd_measure, "Measure a change against control pages")
    p.add_argument("entry", nargs="?", help="entry file (optional)")
    p.add_argument("--before", required=True, metavar="CSV", help="Search Console pages export, first period")
    p.add_argument("--after", required=True, metavar="CSV", help="Search Console pages export, second period")
    p.add_argument(
        "--earlier", metavar="CSV", help="export from before the first period, to test the control pages"
    )
    p.add_argument("--changed", required=True, metavar="TXT", help="changed pages, one URL a line")
    p.add_argument("--control", required=True, metavar="TXT", help="control pages, one URL a line")
    p.add_argument("--metric", choices=entry.METRICS, default="clicks", help="used when no entry is given")
    p.add_argument("--write", action="store_true", help="save the result in the entry")

    p = add(commands, "validate", cmd_validate, "Check entries for mistakes and private data")
    p.add_argument("paths", nargs="+")
    p.add_argument("--publish", action="store_true", help="also check that the entry may be published")

    p = add(commands, "summary", cmd_summary, "Show every entry and its result")
    p.add_argument("dir", nargs="?", default="entries")
    p.add_argument("--write", action="store_true", help="update the table in the folder's README.md")

    add(commands, "types", cmd_types, "List the kinds of change an entry can record")
    add(commands, "rules", cmd_rules, "List the audit rules")
    return top


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return args.run(args)
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
