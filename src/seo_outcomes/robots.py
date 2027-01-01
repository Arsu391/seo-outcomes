"""robots.txt matching as described in RFC 9309 and Google's robots.txt specification.

The standard library's urllib.robotparser does not use longest-match precedence or wildcards,
so it gives different answers from search engines. This module does both.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import quote, urlsplit

MAX_BYTES = 500 * 1024


@dataclass
class Rule:
    allow: bool
    path: str
    regex: re.Pattern[str]


@dataclass
class Group:
    agents: list[str] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)
    crawl_delay: float | None = None


def _normalise(path: str) -> str:
    return quote(path, safe="/%:@!$&'()*+,;=~-._?[]#")


def _compile(path: str) -> re.Pattern[str]:
    anchored = path.endswith("$")
    body = path[:-1] if anchored else path
    pattern = ".*".join(re.escape(part) for part in re.split(r"\*+", body))
    return re.compile(pattern + (r"\Z" if anchored else ""), re.DOTALL)


class Robots:
    """Parsed robots.txt. `status` is the HTTP status the file was served with (0 = no answer)."""

    def __init__(self, text: str = "", status: int = 200):
        self.status = status
        self.groups: list[Group] = []
        self.sitemaps: list[str] = []
        if 200 <= status < 300:
            self._parse(text[:MAX_BYTES])

    @property
    def unavailable(self) -> bool:
        """True when crawlers should hold off: server error, 429 or no answer."""
        return self.status == 0 or self.status == 429 or self.status >= 500

    def _parse(self, text: str) -> None:
        group: Group | None = None
        reading_agents = False
        for raw in text.lstrip("\ufeff").splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, value = (part.strip() for part in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                if not reading_agents or group is None:
                    group = Group()
                    self.groups.append(group)
                    reading_agents = True
                token = re.match(r"[A-Za-z_-]+", value)
                group.agents.append(
                    "*" if value.startswith("*") else (token.group(0).lower() if token else "")
                )
            elif key == "sitemap":
                if value:
                    self.sitemaps.append(value)
            elif key in ("allow", "disallow"):
                reading_agents = False
                if group is not None and value:
                    path = _normalise(value)
                    group.rules.append(Rule(key == "allow", path, _compile(path)))
            elif key == "crawl-delay":
                reading_agents = False
                if group is not None:
                    try:
                        group.crawl_delay = max(0.0, float(value))
                    except ValueError:
                        pass

    def _groups_for(self, agent: str) -> list[Group]:
        named = [g for g in self.groups if agent.lower() in g.agents]
        return named or [g for g in self.groups if "*" in g.agents]

    def allowed(self, agent: str, url: str) -> bool:
        parts = urlsplit(url)
        path = _normalise((parts.path or "/") + (f"?{parts.query}" if parts.query else ""))
        if path == "/robots.txt":
            return True
        best: Rule | None = None
        for group in self._groups_for(agent):
            for rule in group.rules:
                if not rule.regex.match(path):
                    continue
                longer = best is None or len(rule.path) > len(best.path)
                tie = best is not None and len(rule.path) == len(best.path) and rule.allow
                if longer or tie:
                    best = rule
        return best is None or best.allow

    def crawl_delay(self, agent: str) -> float:
        return max((g.crawl_delay or 0.0 for g in self._groups_for(agent)), default=0.0)
