"""Creates, checks and summarises entries: one TOML file for each measured change."""

from __future__ import annotations

import re
import tomllib
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from .rules import change_types

VERDICTS = ("helped", "hurt", "no clear effect", "not enough data")
DESIGNS = ("planned", "retrospective")
STATUSES = ("planned", "measured")
METRICS = ("clicks", "impressions")
MARK = ("<!-- summary:start -->", "<!-- summary:end -->")
ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
PHONE = re.compile(r"(?<![\w.-])\+?\d[\d ()-]{8,}\d(?![\w.-])")
ADDRESS = re.compile(
    r"https?://|www\.|\b[a-z0-9-]+\.(?:com|org|net|io|co|ai|app|dev|pk|uk|us|ca|ae|eu|de|education|info|shop)\b",
    re.IGNORECASE,
)

TEMPLATE = """\
format = 1
id = "{id}"
type = "{type}"            # see: seo-outcomes types
status = "planned"         # planned, then measured
design = "{design}"        # planned = pages chosen before the result was known; otherwise retrospective

[site]
label = "Site A"           # use a neutral label unless the owner agrees to be named
kind = "blog"              # for example: blog, shop, software, service
named = false              # true only when the owner agrees to be named
cleared = false            # true when you have the right to publish this result

[change]
summary = ""               # what was changed, in one or two sentences
reason = ""                # what you expected to happen, and why
date = {day}          # the day the change went live

[plan]
registered = {today}    # the day you chose the pages and dates
changed_pages = ""         # how the changed pages were chosen
control_pages = ""         # how the control pages were chosen, and why they are similar
metric = "clicks"          # clicks or impressions
before = [{b0}, {b1}]
after = [{a0}, {a1}]

[context]
other_changes = []         # anything else that could have moved the numbers, such as a Google update
"""


def new_entry(
    name: str,
    kind: str,
    day: date,
    design: str = "planned",
    window: int = 28,
    lag: int = 7,
    today: date | None = None,
) -> str:
    if not ID.fullmatch(name):
        raise ValueError("Use lowercase letters, numbers and single hyphens in the id.")
    if kind not in change_types():
        raise ValueError(f"Unknown type '{kind}'. Run: seo-outcomes types")
    start = day + timedelta(days=lag)
    return TEMPLATE.format(
        id=name,
        type=kind,
        design=design,
        day=day,
        today=today or date.today(),
        b0=day - timedelta(days=window),
        b1=day - timedelta(days=1),
        a0=start,
        a1=start + timedelta(days=window - 1),
    )


def load_entry(path: str | Path) -> dict:
    try:
        return tomllib.loads(Path(path).read_text("utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path}: {exc}") from None


def _strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, str):
        yield value


def _period(value) -> tuple[date, date] | None:
    good = isinstance(value, list) and len(value) == 2 and all(type(v) is date for v in value)
    return (value[0], value[1]) if good and value[0] <= value[1] else None


def problems(entry: dict, filename: str = "", publish: bool = False) -> list[str]:
    """Everything wrong with an entry. `publish` adds the checks needed before it is made public."""
    bad: list[str] = []

    def section(name: str) -> dict:
        value = entry.get(name)
        if not isinstance(value, dict):
            bad.append(f"[{name}] is missing")
            return {}
        return value

    def one_of(value, allowed, name: str) -> None:
        if value not in allowed:
            bad.append(f"{name} must be one of: {', '.join(allowed)}")

    def text(part: dict, key: str, name: str) -> None:
        if not isinstance(part.get(key), str) or not part[key].strip():
            bad.append(f"{name} is empty")

    if entry.get("format") != 1:
        bad.append("format must be 1")
    name = entry.get("id")
    if not isinstance(name, str) or not ID.fullmatch(name):
        bad.append("id must use lowercase letters, numbers and single hyphens")
    elif filename and Path(filename).stem != name:
        bad.append(f"the file name must be {name}.toml")
    one_of(entry.get("type"), tuple(change_types()), "type")
    one_of(entry.get("status"), STATUSES, "status")
    one_of(entry.get("design"), DESIGNS, "design")

    site, change, plan, context = (section(n) for n in ("site", "change", "plan", "context"))
    for key in ("label", "kind"):
        text(site, key, f"site.{key}")
    for key in ("named", "cleared"):
        if not isinstance(site.get(key), bool):
            bad.append(f"site.{key} must be true or false")
    text(change, "summary", "change.summary")
    text(change, "reason", "change.reason")
    text(plan, "changed_pages", "plan.changed_pages")
    text(plan, "control_pages", "plan.control_pages")
    one_of(plan.get("metric"), METRICS, "plan.metric")
    if not isinstance(context.get("other_changes"), list):
        bad.append("context.other_changes must be a list, which can be empty")

    live, registered = change.get("date"), plan.get("registered")
    if type(live) is not date:
        bad.append("change.date must be a date")
    if type(registered) is not date:
        bad.append("plan.registered must be a date")
    before, after = _period(plan.get("before")), _period(plan.get("after"))
    if before is None or after is None:
        bad.append("plan.before and plan.after must each be [first day, last day]")
    else:
        lengths = [(p[1] - p[0]).days + 1 for p in (before, after)]
        if lengths[0] != lengths[1]:
            bad.append(f"the periods differ in length ({lengths[0]} and {lengths[1]} days)")
        if lengths[0] % 7:
            bad.append("use whole weeks, so both periods hold the same weekdays")
        if type(live) is date and not before[1] < live <= after[0]:
            bad.append(
                "the change date must fall after the first period and not after the start of the second"
            )
        if entry.get("design") == "planned" and type(registered) is date and registered >= after[0]:
            bad.append("a planned entry must be registered before the second period starts")

    result = entry.get("result")
    if entry.get("status") == "measured" and not isinstance(result, dict):
        bad.append("a measured entry needs a [result]. Run: seo-outcomes measure")
    if isinstance(result, dict):
        one_of(result.get("verdict"), VERDICTS, "result.verdict")
        numbers = [result.get(k) for k in ("effect", "low", "high")]
        if result.get("verdict") in VERDICTS[:3]:
            if not all(isinstance(n, int | float) and not isinstance(n, bool) for n in numbers):
                bad.append("result needs effect, low and high")
            else:
                effect, low, high = numbers
                expected = "helped" if low > 1 else "hurt" if high < 1 else "no clear effect"
                if not 0 < low <= effect <= high or expected != result["verdict"]:
                    bad.append("result.verdict does not match its numbers")

    words = list(_strings(entry))
    if any(EMAIL.search(w) for w in words):
        bad.append("remove the email address")
    if any(PHONE.search(DATE.sub("", w)) for w in words):
        bad.append("remove the phone number")
    if site.get("named") is False and any(ADDRESS.search(w) for w in words):
        bad.append("remove web addresses, because the site is not named")
    if publish and site.get("cleared") is not True:
        bad.append("site.cleared must be true before this entry is published")
    return bad


def _band(value: float) -> str:
    for limit in (100, 1_000, 10_000, 100_000):
        if value < limit:
            return f"under {limit:,}"
    return "100,000 or more"


def result_block(result: dict, measured: date, moved_earlier: bool | None) -> str:
    """The [result] part of an entry. Totals are given as a range, so exact traffic stays private."""
    smallest = min(result[k] for k in ("changed_before", "changed_after", "control_before", "control_after"))
    lines = ["", "[result]", f'verdict = "{result["verdict"]}"']
    if result["effect"] is not None:
        lines += [f"{k} = {result[k]:.6f}" for k in ("effect", "low", "high")]
    lines += [
        f"pages_changed = {result['pages_changed']}",
        f"pages_control = {result['pages_control']}",
        f'smallest_group = "{_band(smallest)}"  # total in the smallest group and period',
        f"measured = {measured}",
    ]
    if moved_earlier is not None:
        lines.append(f"groups_moved_apart_before = {str(moved_earlier).lower()}")
    return "\n".join(lines) + "\n"


def summary(entries: list[dict]) -> str:
    """A table of every entry. Poor and unclear results are counted in full view."""
    if not entries:
        return "There are no entries yet."
    types = change_types()
    counts = Counter((e["type"], e["result"]["verdict"]) for e in entries if "result" in e)
    waiting = Counter(e["type"] for e in entries if "result" not in e)
    lines = [
        "| Change | Helped | Hurt | No clear effect | Not enough data | Waiting |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for name in types:
        row = [counts[(name, v)] for v in VERDICTS] + [waiting[name]]
        if any(row):
            lines.append(f"| {types[name]['name']} | " + " | ".join(map(str, row)) + " |")
    lines += [
        "",
        "| Entry | Change | Design | Effect | Likely range | Verdict |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for e in sorted(entries, key=lambda e: e["id"]):
        r = e.get("result", {})
        sized = r.get("effect") is not None
        effect = f"{(r['effect'] - 1) * 100:+.0f}%" if sized else ""
        likely = f"{(r['low'] - 1) * 100:+.0f}% to {(r['high'] - 1) * 100:+.0f}%" if sized else ""
        link = f"[{e['id']}]({e['id']}.toml)"
        cells = [link, types[e["type"]]["name"], e["design"], effect, likely, r.get("verdict", "waiting")]
        lines.append(f"| {' | '.join(cells)} |")
    return "\n".join(lines)


def write_summary(readme: Path, table: str) -> None:
    text = readme.read_text("utf-8")
    if MARK[0] not in text or MARK[1] not in text:
        raise ValueError(f"{readme} needs the lines {MARK[0]} and {MARK[1]}")
    head, rest = text.split(MARK[0], 1)
    tail = rest.split(MARK[1], 1)[1]
    readme.write_text(f"{head}{MARK[0]}\n{table}\n{MARK[1]}{tail}", "utf-8")
