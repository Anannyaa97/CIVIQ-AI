import json

import pytest

import config
from services import ai_service

ARGS = ("Garbage overflowing", "The garbage bin is overflowing and smells bad.", "Market Road")
GOOD = dict(category="Waste Management", summary="s", main_problem="m", severity="s",
            public_impact="p", priority="Medium", priority_reason="r", keywords=["bin"],
            department="d", next_action="n", needs_human_review=False)


@pytest.mark.parametrize("title,expected", [
    ("Pothole on road", "Road Damage and Potholes"),
    ("Garbage not collected", "Waste Management"),
    ("Blocked drain", "Drainage and Waterlogging"),
    ("Streetlight dead", "Streetlight and Electricity"),
    ("Something odd", "Other")])
def test_fallback_classification(title, expected):
    assert ai_service.classify(title, "") == expected


def test_no_key_is_labelled_rule_based():
    r = ai_service.analyze(*ARGS, consent=False)
    assert r["source"] == "rule-based" and "not configured" in r["note"]


def configure(monkeypatch, reply):
    monkeypatch.setattr(config, "gemini_key", lambda: "test-key")
    monkeypatch.setattr(ai_service, "_generate", reply)


def test_valid_ai_response_and_cache(monkeypatch, db):
    calls = []
    configure(monkeypatch, lambda p, s: calls.append(p) or json.dumps(GOOD))
    for _ in range(2):
        r = ai_service.analyze(*ARGS, db=db)
    assert r["source"].startswith("Gemini") and len(calls) == 1


@pytest.mark.parametrize("reply", ["not json", json.dumps({**GOOD, "priority": "Urgent"}),
                                   TimeoutError()])
def test_bad_response_or_error_falls_back(monkeypatch, reply):
    def fake(p, s):
        if isinstance(reply, Exception):
            raise reply
        return reply

    configure(monkeypatch, fake)
    assert ai_service.analyze(*ARGS)["source"] == "rule-based"


def test_consent_and_redaction(monkeypatch):
    sent = []
    configure(monkeypatch, lambda p, s: sent.append(p) or json.dumps(GOOD))
    assert ai_service.analyze(*ARGS, consent=False)["source"] == "rule-based" and not sent
    ai_service.analyze("Garbage here", "Call 98765 43210 or a@b.com about the bin.", "Road")
    assert "43210" not in sent[0] and "a@b.com" not in sent[0]
