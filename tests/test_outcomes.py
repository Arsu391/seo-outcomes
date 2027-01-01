import importlib.util
import math
import shutil
from datetime import date
from pathlib import Path

import pytest

from seo_outcomes import entry, measure
from seo_outcomes.cli import main

ROOT = Path(__file__).parents[1]
EXAMPLE = ROOT / "examples/title-rewrite"
DATA = [
    *("--before", str(EXAMPLE / "before.csv"), "--after", str(EXAMPLE / "after.csv")),
    *("--changed", str(EXAMPLE / "changed.txt"), "--control", str(EXAMPLE / "control.txt")),
]


def urls(name, count):
    return [f"https://example.com/{name}/{i}/" for i in range(count)]


def compare(changed_after, control_after, before=100, pages=10):
    a, b = urls("a", pages), urls("b", pages)
    first = dict.fromkeys(a + b, before)
    second = dict(zip(a + b, changed_after + control_after, strict=True))
    return measure.compare(a, b, first, second)


@pytest.mark.parametrize(
    ("df", "expected"), [(1, 12.706), (2, 4.303), (5, 2.571), (10, 2.228), (30, 2.042), (1000, 1.962)]
)
def test_t_table(df, expected):
    assert measure.t_critical(df) == pytest.approx(expected, abs=0.001)


def test_a_rise_shared_by_both_groups_is_not_credited():
    result = compare([150] * 10, [150] * 10)
    assert result["effect"] == pytest.approx(1)
    assert result["verdict"] == "no clear effect"


def test_clear_changes():
    assert compare([200, 210, 190, 205, 195] * 2, [100, 104, 96, 101, 99] * 2)["verdict"] == "helped"
    assert compare([50, 55, 45, 52, 48] * 2, [100, 104, 96, 101, 99] * 2)["verdict"] == "hurt"


def test_one_page_that_jumped_is_not_a_pattern():
    result = compare([1500] + [100] * 9, [100] * 10)
    assert result["effect"] > 2
    assert result["verdict"] == "not enough data"


def test_too_little_data():
    assert compare([9] * 4, [9] * 4, pages=4)["verdict"] == "not enough data"
    result = compare([5] * 10, [1] * 10, before=5)
    assert result["verdict"] == "not enough data"
    assert result["effect"] is None
    assert compare([0] * 10, [100] * 10)["verdict"] == "not enough data"


def test_page_in_both_lists_is_refused():
    with pytest.raises(measure.DataError, match="both lists"):
        measure.compare(["https://a.test/"], ["https://a.test/"], {}, {})


def test_wrong_verdicts_stay_rare():
    spec = importlib.util.spec_from_file_location("calibrate", ROOT / "scripts/calibrate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for clicks in (1000, 10000):
        no_effect = module.rates(clicks, 20, 1.0, trials=300)
        assert no_effect["helped"] + no_effect["hurt"] < 0.09  # 5% expected
    assert module.rates(10000, 20, 2.0, trials=100)["helped"] > 0.9


def write(tmp_path, text, name="x.csv"):
    path = tmp_path / name
    path.write_text(text, "utf-8")
    return path


def test_export_reading(tmp_path):
    path = write(
        tmp_path, '\ufeffTop pages,Clicks,Impressions\nhttps://a.test/x#a,"1,200",9\nhttps://a.test/x,3,1\n'
    )
    assert measure.read_export(path) == ({"https://a.test/x": 1203.0}, 2)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("Query,Clicks\na,1\n", "no page column"),
        ("Top pages,Last 28 days Clicks,Previous 28 days Clicks\nhttps://a.test/,1,2\n", "comparison export"),
        ("Page,Position\nhttps://a.test/,1\n", "no 'clicks' column"),
        ("Page,Clicks\nhttps://a.test/,many\n", "line 2: 'clicks' is not a number"),
        ("Page,Clicks\nhttps://a.test/,-4\n", "zero or more"),
        ("Page,Clicks\nhello,1\n", "not a web address"),
        ("", "no page column"),
    ],
)
def test_bad_exports_are_explained(tmp_path, text, message):
    with pytest.raises(measure.DataError, match=message):
        measure.read_export(write(tmp_path, text))


def good():
    return entry.load_entry(EXAMPLE / "example-title-rewrite.toml")


def test_example_is_valid():
    assert entry.problems(good(), "example-title-rewrite.toml", publish=True) == []


@pytest.mark.parametrize(
    ("part", "key", "value", "message"),
    [
        ("change", "summary", "", "change.summary is empty"),
        ("change", "summary", "Asked sam@shop.test", "email"),
        ("change", "reason", "Call +92 300 1234567 now", "phone"),
        ("change", "reason", "Seen on www.shop.test", "web addresses"),
        ("site", "label", "myshop.com", "web addresses"),
        ("site", "cleared", False, "site.cleared"),
        ("plan", "metric", "rank", "plan.metric"),
        ("plan", "registered", date(2026, 9, 14), "registered before"),
        ("plan", "after", [date(2026, 9, 14), date(2026, 9, 27)], "differ in length"),
        ("plan", "after", [date(2026, 9, 1), date(2026, 9, 28)], "change date must fall"),
        ("plan", "before", [date(2026, 9, 6), date(2026, 8, 10)], "must each be"),
    ],
)
def test_entry_mistakes(part, key, value, message):
    record = good()
    record[part][key] = value
    assert any(message in p for p in entry.problems(record, publish=True))


def test_dates_are_not_mistaken_for_phone_numbers():
    record = good()
    record["context"]["other_changes"] = [
        "Google core update, 2026-09-10 to 2026-09-20",
        "404 pages: 1,234,567",
    ]
    assert entry.problems(record, publish=True) == []


def test_verdict_must_match_numbers():
    record = good()
    record["result"] = {"verdict": "helped", "effect": 1.1, "low": 0.9, "high": 1.3}
    assert "result.verdict does not match its numbers" in entry.problems(record)


def test_new_then_measure_then_summary(tmp_path, capsys):
    assert (
        main(["new", "a-test", "--type", "title-rewrite", "--date", "2026-09-07", "--dir", str(tmp_path)])
        == 0
    )
    assert main(["new", "a-test", "--type", "title-rewrite", "--dir", str(tmp_path)]) == 2
    assert main(["new", "Bad Name", "--type", "title-rewrite", "--dir", str(tmp_path)]) == 2
    assert main(["new", "b-test", "--type", "nope", "--dir", str(tmp_path)]) == 2
    assert main(["validate", str(tmp_path)]) == 1  # the empty fields are reported
    (tmp_path / "a-test.toml").unlink()

    target = tmp_path / "example-title-rewrite.toml"
    shutil.copy(EXAMPLE / target.name, target)
    (tmp_path / "README.md").write_text("# Entries\n\n<!-- summary:start -->\n<!-- summary:end -->\n\nEnd\n")
    assert main(["measure", str(target), *DATA, "--earlier", str(EXAMPLE / "earlier.csv"), "--write"]) == 0
    record = entry.load_entry(target)
    assert record["status"] == "measured"
    assert record["result"]["verdict"] == "no clear effect"
    assert record["result"]["groups_moved_apart_before"] is False
    assert "changed_before" not in target.read_text()  # exact totals stay private
    assert main(["validate", "--publish", str(tmp_path)]) == 0
    assert main(["measure", str(target), *DATA, "--write"]) == 2  # never overwritten
    assert main(["summary", str(tmp_path), "--write"]) == 0
    text = (tmp_path / "README.md").read_text()
    assert "| Title rewritten | 0 | 0 | 1 | 0 | 0 |" in text
    assert text.endswith("End\n")


def test_measure_without_an_entry(capsys):
    assert main(["measure", *DATA]) == 0
    out = capsys.readouterr().out
    assert "1318 to 2031" in out  # up 54% on its own
    assert "+18% (likely range -7% to +49%)" in out
    assert "Verdict: no clear effect" in out
    assert main(["measure", *DATA, "--write"]) == 2


def test_warning_when_groups_were_already_apart(tmp_path, capsys):
    rows = (EXAMPLE / "before.csv").read_text().splitlines()
    changed = set(measure.read_urls(EXAMPLE / "changed.txt"))
    for i, row in enumerate(rows[1:], 1):
        cells = row.split(",")
        if cells[0] in changed:
            cells[1] = str(int(cells[1]) // 3)
        rows[i] = ",".join(cells)
    earlier = write(tmp_path, "\n".join(rows))
    assert main(["measure", *DATA, "--earlier", str(earlier)]) == 0
    assert "already moving apart" in capsys.readouterr().out


def test_empty_log():
    assert entry.summary([]) == "There are no entries yet."
    assert math.isinf(measure._group(["https://a.test/"], {}, {}).variance)
