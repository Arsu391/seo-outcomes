"""Checks that links between files in this repository work. Links to other sites are not requested."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def anchors(path: Path) -> set[str]:
    heads = re.findall(r"(?m)^#+ (.+)$", path.read_text("utf-8"))
    return {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in heads}


bad = []
for page in sorted(ROOT.rglob("*.md")):
    if any(part.startswith(".venv") for part in page.parts):
        continue
    text = re.sub(r"```.*?```", "", page.read_text("utf-8"), flags=re.DOTALL)
    for link in re.findall(r"\]\(([^)\s]+)\)", text):
        if re.match(r"[a-z]+:", link):
            continue
        name, _, anchor = link.partition("#")
        target = (page.parent / name).resolve() if name else page
        if not target.exists():
            bad.append(f"{page.relative_to(ROOT)}: {link} does not exist")
        elif anchor and target.suffix == ".md" and anchor not in anchors(target):
            bad.append(f"{page.relative_to(ROOT)}: {link} has no such heading")
if bad:
    sys.exit("\n".join(bad))
print("All links between files work")
