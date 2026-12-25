"""Tests for the eval runner: honest scoring, frozen data and saved files."""

import hashlib
import json
import sys
from collections import Counter
from datetime import date

import pytest

import run_agent_evals as evals
from agent import Run
from run_agent_evals import EvalSet, join_public, load_sets, measure, p95, quality, report, wilson
from triage import triage

TODAY = date(2027, 1, 4)
TEXT = "Role: AI Automation Engineer\nLocation: Remote\nKey skills:\n- Python\n- MCP\n- n8n"
ROWS = [{"id": name, "input": TEXT, "expected": "shortlist", "tags": []} for name in ("a", "b")]


def scored(provider="deepseek", decision="review", fallback=None, **extra):
    result = triage("a", TEXT, TODAY).model_copy(update={
        "decision": decision, "reasons": ["Model reason", 'From the post: "quote"']})
    return Run("a", provider, "some-model", result, fallback, seconds=1.5, cost=0.001,
               submitted=1, requests=1, **extra)


def text_for(runs, rows=ROWS, **options):
    eval_set = EvalSet("demo", "Demo posts", TODAY, rows, **options)
    return report([(eval_set, measure(rows, TODAY), runs)], "2026-12-25", 0.5)


def test_fallbacks_are_never_credited_to_the_model():
    text = text_for([scored(), scored(decision="shortlist", fallback="deepseek API error 429")])
    assert "| Decision accuracy | 100% (2 of 2) | 0% (0 of 1) |" in text
    assert "| Posts that fell back to the rules | Not applicable | 50% (1 of 2) |" in text
    assert "whole system, with fallbacks | Not applicable | 50% (1 of 2) |" in text


def test_no_key_says_not_measured():
    text = text_for(None)
    assert "has not been measured" in text
    assert "| Decision accuracy | 100% (2 of 2) | Not measured |" in text


def test_public_report_leaves_out_quotes_from_the_agent():
    assert '"quote"' in text_for([scored(), scored()])
    hidden = text_for([scored(), scored()], quotes=False)
    assert '"quote"' not in hidden and "Model reason" in hidden


def test_metrics():
    pairs = [("shortlist", "shortlist"), ("shortlist", "reject"), ("reject", "shortlist"),
             ("review", "review")]
    found = quality(pairs)
    assert found["Decision accuracy"] == "50% (2 of 4)"
    assert found["Shortlist precision"] == found["Shortlist recall"] == "50% (1 of 2)"
    assert found["Critical errors: good fits rejected"] == "1"
    assert found["Critical errors: poor fits shortlisted"] == "1"
    assert p95([float(n) for n in range(1, 21)]) == 19.0
    low, high = wilson(8, 10)
    assert (round(low, 2), round(high, 2)) == (0.49, 0.94)


def test_changed_public_text_stops_the_run():
    row = {"id": "p", "sha256": hashlib.sha256(b"frozen").hexdigest(), "group": "g"}
    assert join_public([row], [{"id": "p", "input": "frozen"}])[0]["tags"] == ["g"]
    for texts in ([{"id": "p", "input": "edited"}], []):
        with pytest.raises(SystemExit, match="SHA-256"):
            join_public([row], texts)


def test_public_labels_are_complete():
    rows = evals.read(evals.PUBLIC / "manifest.jsonl")
    assert Counter(row["expected"] for row in rows) == {"shortlist": 4, "review": 17, "reject": 7}
    assert all(row["why"] and row["source"].startswith("https://") for row in rows)
    assert not any("input" in row for row in rows)


def test_missing_public_text_skips_only_that_set(monkeypatch, tmp_path):
    monkeypatch.setattr(evals, "PUBLIC", tmp_path)
    sets = load_sets()
    assert [(s.key, len(s.rows)) for s in sets] == [("invented", 18), ("adversarial", 24)]


def test_hard_posts_are_balanced_and_new():
    rows = evals.read(evals.PROJECT / "data" / "agent_eval_posts.jsonl")
    assert Counter(row["expected"] for row in rows) == {"shortlist": 8, "review": 8, "reject": 8}
    used = {row["input"] for row in evals.read(evals.PROJECT / "data" / "eval_posts.jsonl")}
    assert not used & {row["input"] for row in rows}


@pytest.fixture
def outputs(monkeypatch, tmp_path):
    monkeypatch.setattr(evals, "REPORT", tmp_path / "report.md")
    monkeypatch.setattr(evals, "TRACES", tmp_path / "traces")
    monkeypatch.setattr(evals, "SAVED", tmp_path / "saved.jsonl")
    monkeypatch.setattr(evals, "PUBLIC", tmp_path)
    monkeypatch.setattr("run_evals.RUNS", 1)
    return tmp_path


def test_mock_eval_saves_nothing_and_gives_no_score(outputs, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["run_agent_evals.py", "--provider", "mock"])
    evals.main()
    assert "there is no score" in capsys.readouterr().out
    assert list(outputs.iterdir()) == []


def test_real_run_can_be_reported_again_without_new_calls(outputs, monkeypatch, capsys):
    from providers import MockProvider

    class Pretend(MockProvider):
        name = "deepseek"

    monkeypatch.setattr(evals, "make_provider", lambda *_: (Pretend(), None))
    monkeypatch.setattr(sys, "argv", ["run_agent_evals.py"])
    evals.main()
    first = (outputs / "report.md").read_text(encoding="utf-8")
    assert len((outputs / "traces" / "adversarial.jsonl").read_text().splitlines()) == 24
    assert {json.loads(line)["provider"] for line in
            (outputs / "traces" / "invented.jsonl").read_text().splitlines()} == {"deepseek"}

    monkeypatch.setattr(evals, "make_provider", lambda *_: (None, "no key"))
    monkeypatch.setattr(sys, "argv", ["run_agent_evals.py", "--from-saved"])
    evals.main()
    again = (outputs / "report.md").read_text(encoding="utf-8")

    def stable(text):  # The rules are timed again, so their speed can change.
        return [line for line in text.splitlines() if "Latency" not in line]

    assert stable(first) == stable(again)
