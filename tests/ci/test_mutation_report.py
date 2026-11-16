"""The report of the weekly mutation job (scripts/ci/mutation_report.py, issue #261)."""

import importlib.util
import io
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = REPO_ROOT / "scripts" / "ci" / "mutation_report.py"

_spec = importlib.util.spec_from_file_location("mutation_report", MODULE_PATH)
assert _spec and _spec.loader
mutation_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mutation_report)

RESULTS = """\
/venv/mutmut/configuration.py:143: UserWarning: something mutmut warns about
    services.common.track_form.x_classify__mutmut_1: killed
    services.common.track_form.x_classify__mutmut_2: survived
    services.common.track_form.x_classify__mutmut_3: timeout
    services.common.track_form.x_classify__mutmut_4: no tests
    services.common.store_lookup.xǁ_Paceǁ__init____mutmut_1: survived
    services.common.store_lookup.xǁ_Paceǁ__init____mutmut_2: killed
"""


def test_a_method_mutant_is_counted_under_its_module():
    """The class and method part of a name is not mistaken for a module."""
    counts, _ = mutation_report.parse(io.StringIO(RESULTS))
    assert set(counts) == {"services.common.track_form", "services.common.store_lookup"}
    assert counts["services.common.store_lookup"]["survived"] == 1
    assert counts["services.common.store_lookup"]["killed"] == 1


def test_lines_that_are_not_results_are_ignored():
    """mutmut prints warnings into the same output."""
    counts, _ = mutation_report.parse(io.StringIO(RESULTS))
    assert sum(sum(row.values()) for row in counts.values()) == 6


def test_survivors_are_listed_by_name():
    """The list is what `mutmut show <name>` takes."""
    _, survivors = mutation_report.parse(io.StringIO(RESULTS))
    assert survivors == [
        "services.common.store_lookup.xǁ_Paceǁ__init____mutmut_1",
        "services.common.track_form.x_classify__mutmut_2",
    ]


def test_a_timeout_counts_as_killed_and_untested_code_only_lowers_the_first_score():
    """killed 1 + timeout 1 of 4 mutants; of the 3 with a test, 2 were noticed."""
    total, of_all, of_tested = mutation_report.scores({"killed": 1, "survived": 1, "timeout": 1, "no tests": 1})
    assert total == 4
    assert of_all == 50.0
    assert round(of_tested, 2) == 66.67


def test_a_module_without_any_test_scores_zero_instead_of_failing():
    """No division by zero for a module where every mutant has no test."""
    assert mutation_report.scores({"no tests": 5}) == (5, 0.0, 0.0)


def test_main_writes_the_report_survivors_and_summary(tmp_path, monkeypatch, capsys):
    """The job publishes these three files as its artifact."""
    monkeypatch.setattr("sys.stdin", io.StringIO(RESULTS))
    assert mutation_report.main(["mutation_report.py", str(tmp_path)]) == 0

    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "| services.common.track_form | 4 | 1 | 1 | 1 | 1 | 50.0% | 66.7% |" in report
    assert "| **Total** | 6 |" in report
    assert report in capsys.readouterr().out

    assert len((tmp_path / "survivors.txt").read_text(encoding="utf-8").splitlines()) == 2

    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["total"]["total"] == 6
    assert summary["total"]["killed_of_all"] == 50.0
    assert summary["modules"]["services.common.track_form"]["killed_of_tested"] == 66.67


def test_main_fails_when_mutmut_produced_nothing(tmp_path, monkeypatch):
    """An empty run means the tool broke, which the job must not report as a score."""
    monkeypatch.setattr("sys.stdin", io.StringIO("Traceback (most recent call last):\n"))
    assert mutation_report.main(["mutation_report.py", str(tmp_path)]) == 1
