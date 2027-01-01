"""Compares changed pages with control pages, before and after a change.

effect = (changed after / changed before) / (control after / control before)

The uncertainty is worked out from how much individual pages moved, so one page that jumped cannot
pass for a pattern. docs/method.md explains each step and its limits.
"""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .fetch import clean_url

MIN_PAGES = 5
MIN_COUNT = 30
WIDE = 2.0
CONFIDENCE = 0.95
EXPORT_LIMIT = 1000

URL_NAMES = {"page", "pages", "top pages", "url", "landing page"}


class DataError(ValueError):
    """The input cannot be used. The message says what to change."""


def read_export(path: str | Path, metric: str = "clicks") -> tuple[dict[str, float], int]:
    """Reads a Search Console pages export. Returns {url: total} and the number of rows."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        rows = csv.DictReader(handle)
        names = {(name or "").strip().lower(): name for name in rows.fieldnames or []}
        url_column = next((names[n] for n in names if n in URL_NAMES), None)
        if url_column is None:
            raise DataError(f"{path}: no page column. Export the Pages table from Search Console.")
        if metric not in names:
            if any(metric in name for name in names):
                raise DataError(f"{path}: this is a comparison export. Export each period on its own.")
            raise DataError(f"{path}: no '{metric}' column.")
        totals: dict[str, float] = defaultdict(float)
        count = 0
        for number, row in enumerate(rows, 2):
            url = clean_url(row[url_column] or "")
            if url is None:
                raise DataError(f"{path}, line {number}: not a web address.")
            try:
                value = float((row[names[metric]] or "").replace(",", ""))
            except ValueError:
                raise DataError(f"{path}, line {number}: '{metric}' is not a number.") from None
            if value < 0 or not math.isfinite(value):
                raise DataError(f"{path}, line {number}: '{metric}' must be zero or more.")
            totals[url] += value
            count += 1
    return dict(totals), count


def read_urls(path: str | Path) -> list[str]:
    urls: dict[str, None] = {}
    for number, line in enumerate(Path(path).read_text("utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        url = clean_url(line)
        if url is None:
            raise DataError(f"{path}, line {number}: not a web address.")
        urls[url] = None
    return list(urls)


def _t_cdf(t: float, df: float) -> float:
    """Student's t distribution function, by Simpson's rule on t = sqrt(df) * tan(angle)."""
    top = math.atan(abs(t) / math.sqrt(df))
    steps = 400
    width = top / steps
    total = sum(
        (1 if i in (0, steps) else 4 if i % 2 else 2) * math.cos(i * width) ** (df - 1)
        for i in range(steps + 1)
    )
    scale = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi)
    half = scale * total * width / 3
    return 0.5 + half if t >= 0 else 0.5 - half


def t_critical(df: float, confidence: float = CONFIDENCE) -> float:
    goal = 0.5 + confidence / 2
    low, high = 0.0, 2.0
    while _t_cdf(high, df) < goal and high < 1e6:
        high *= 2
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if _t_cdf(middle, df) < goal else (low, middle)
    return (low + high) / 2


@dataclass
class Group:
    pages: int
    before: float
    after: float
    log_ratio: float
    variance: float
    df: float


def _group(urls: list[str], before: dict[str, float], after: dict[str, float]) -> Group:
    pairs = [(before.get(u, 0.0), after.get(u, 0.0)) for u in urls]
    total_before = sum(b for b, _ in pairs)
    total_after = sum(a for _, a in pairs)
    if not total_before or not total_after:
        return Group(len(pairs), total_before, total_after, 0.0, math.inf, 1.0)
    ratio = total_after / total_before
    n = len(pairs)
    spread = sum((a - ratio * b) ** 2 for b, a in pairs) * n / max(1, n - 1)
    variance = spread / total_after**2
    counting = 1 / total_before + 1 / total_after  # the least that random counting alone would give
    shares = [(b + a) / (total_before + total_after) for b, a in pairs]
    effective = 1 / sum(s * s for s in shares)  # one dominant page counts as about one page
    return Group(
        n, total_before, total_after, math.log(ratio), max(variance, counting), max(1.0, effective - 1)
    )


def compare(
    changed: list[str], control: list[str], before: dict[str, float], after: dict[str, float]
) -> dict:
    """Returns the effect as a ratio (1.0 = no difference), its likely range and a verdict."""
    both = set(changed) & set(control)
    if both:
        raise DataError(f"{len(both)} page(s) are in both lists, for example {sorted(both)[0]}")
    a, b = _group(changed, before, after), _group(control, before, after)
    result = {
        "pages_changed": a.pages,
        "pages_control": b.pages,
        "changed_before": a.before,
        "changed_after": a.after,
        "control_before": b.before,
        "control_after": b.after,
        "effect": None,
        "low": None,
        "high": None,
    }
    smallest = min(a.before, a.after, b.before, b.after)
    if min(a.pages, b.pages) < MIN_PAGES:
        return {
            **result,
            "verdict": "not enough data",
            "reason": f"Each group needs {MIN_PAGES} or more pages.",
        }
    if smallest < MIN_COUNT:
        reason = f"Each group needs {MIN_COUNT} or more in each period. The smallest was {smallest:g}."
        return {**result, "verdict": "not enough data", "reason": reason}
    variance = a.variance + b.variance
    df = variance**2 / (a.variance**2 / a.df + b.variance**2 / b.df)
    log_effect = a.log_ratio - b.log_ratio
    margin = t_critical(df) * math.sqrt(variance)
    effect, low, high = (math.exp(min(50, v)) for v in (log_effect, log_effect - margin, log_effect + margin))
    result |= {"effect": effect, "low": low, "high": high}
    if low > 1:
        verdict, reason = "helped", "The whole likely range is above no difference."
    elif high < 1:
        verdict, reason = "hurt", "The whole likely range is below no difference."
    elif high / low > WIDE:
        verdict, reason = "not enough data", "The likely range is too wide to say anything useful."
    else:
        verdict, reason = "no clear effect", "The likely range includes no difference."
    return {**result, "verdict": verdict, "reason": reason}


def warnings_for(counts: dict[str, int], urls: list[str], periods: list[dict[str, float]]) -> list[str]:
    notes = [
        f"{name} has {EXPORT_LIMIT} rows, which is the Search Console export limit. Missing pages count as 0."
        for name, rows in counts.items()
        if rows == EXPORT_LIMIT
    ]
    absent = [u for u in urls if not any(u in p for p in periods)]
    if absent:
        notes.append(
            f"{len(absent)} listed page(s) are in neither export and count as 0, for example {absent[0]}"
        )
    return notes


def percent(ratio: float) -> str:
    return f"{(ratio - 1) * 100:+.0f}%"
