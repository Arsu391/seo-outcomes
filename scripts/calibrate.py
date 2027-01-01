"""Checks how often `measure` is wrong, using invented data where the true effect is known.

Each page gets its own traffic level, drifts at random between periods, and has random daily counts.
Both groups share a season shift. Run: python scripts/calibrate.py
"""

import math
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from seo_outcomes.measure import compare  # noqa: E402

DRIFT = 0.35
SEASON = 1.15


def poisson(rng: random.Random, mean: float) -> int:
    if mean > 50:
        return max(0, round(rng.gauss(mean, math.sqrt(mean))))
    limit, count, product = math.exp(-mean), 0, rng.random()
    while product > limit:
        count += 1
        product *= rng.random()
    return count


def trial(rng: random.Random, clicks: int, pages: int, effect: float) -> str:
    """One invented site. `clicks` is the total for both groups in the first period."""
    urls = [f"https://a.test/{i}" for i in range(2 * pages)]
    weights = [rng.lognormvariate(0, 1) for _ in urls]
    scale = clicks / sum(weights)
    before, after = {}, {}
    for i, url in enumerate(urls):
        mean = weights[i] * scale
        drift = rng.lognormvariate(-(DRIFT**2) / 2, DRIFT)
        before[url] = poisson(rng, mean)
        after[url] = poisson(rng, mean * drift * SEASON * (effect if i < pages else 1))
    return compare(urls[:pages], urls[pages:], before, after)["verdict"]


def rates(clicks: int, pages: int, effect: float, trials: int = 400, seed: int = 1) -> dict[str, float]:
    rng = random.Random(f"{seed}-{clicks}-{pages}-{effect}")
    counts = Counter(trial(rng, clicks, pages, effect) for _ in range(trials))
    return {k: counts[k] / trials for k in ("helped", "hurt", "no clear effect", "not enough data")}


if __name__ == "__main__":
    print(
        "| Clicks | Pages in each group | True effect | Helped | Hurt | No clear effect | Not enough data |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for clicks, pages in ((300, 20), (1000, 20), (10000, 20), (10000, 100)):
        for effect in (1.0, 1.25, 1.5, 2.0):
            r = rates(clicks, pages, effect)
            shown = " | ".join(f"{v:.0%}" for v in r.values())
            print(f"| {clicks:,} | {pages} | {(effect - 1) * 100:+.0f}% | {shown} |")
