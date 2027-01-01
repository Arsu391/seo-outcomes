import re
import subprocess
import sys
from pathlib import Path

import pytest

from seo_outcomes import __version__, bench
from seo_outcomes.benchsites import CORRECT, FAULTS
from seo_outcomes.rules import rules

ROOT = Path(__file__).parents[1]
SKILLS = sorted((ROOT / "skills").iterdir())


@pytest.mark.parametrize("folder", SKILLS, ids=lambda p: p.name)
def test_skill_follows_the_specification(folder):
    text = (folder / "SKILL.md").read_text("utf-8")
    header = dict(line.split(": ", 1) for line in text.split("---")[1].strip().splitlines())
    assert header["name"] == folder.name
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder.name) and len(folder.name) <= 64
    assert 0 < len(header["description"]) <= 1024
    assert len(header["compatibility"]) <= 500


def test_commands_named_in_the_documents_exist():
    from seo_outcomes.cli import parser

    commands = set(next(a for a in parser()._actions if a.dest == "command").choices)
    pages = [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("skills/*/SKILL.md")]
    for page in pages:
        for name in re.findall(r"(?:^|`)seo-outcomes ([a-z]+)", page.read_text("utf-8"), re.MULTILINE):
            assert name in commands, f"{page.name}: {name}"


@pytest.mark.parametrize("script", [["make_docs.py", "--check"], ["check_links.py"]])
def test_scripts(script):
    done = subprocess.run(
        [sys.executable, ROOT / "scripts" / script[0], *script[1:]], capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr


def test_numbers_in_the_documents_are_current():
    readme = (ROOT / "README.md").read_text("utf-8")
    assert f"{len(FAULTS)} of {len(FAULTS)}" in readme
    assert f"0 of {len(CORRECT)}" in readme
    page = (ROOT / "docs/benchmark.md").read_text("utf-8")
    assert f"{len(FAULTS)} planted faults and {len(CORRECT)} correct setups" in page
    assert f"{sum(f[0] == 'workshop' for f in FAULTS)} planted faults, next to" in page
    assert all(f"| {name} |" in page for name in bench.SITES)
    changes = (ROOT / "CHANGELOG.md").read_text("utf-8")
    assert f"checks {len(rules())} rules" in changes
    assert __version__ in changes
    assert f'version = "{__version__}"' in (ROOT / "pyproject.toml").read_text("utf-8")
