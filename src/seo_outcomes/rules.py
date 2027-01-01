"""Loads the rule and source registry."""

from __future__ import annotations

import tomllib
from functools import cache
from importlib.resources import files

SEVERITIES = ("critical", "high", "medium", "low", "info")


@cache
def load(name: str = "rules") -> dict:
    return tomllib.loads(files("seo_outcomes").joinpath(f"data/{name}.toml").read_text("utf-8"))


def rules() -> dict[str, dict]:
    return load()["rules"]


def sources() -> dict[str, dict]:
    return load()["sources"]


def change_types() -> dict[str, dict]:
    return load("changes")["types"]
