from services.priority_service import assess

ROAD = "Road Damage and Potholes"


def test_live_wire_is_critical():
    r = assess("Exposed live wire", "A live wire is sparking beside the school bus stop.",
               "Streetlight and Electricity")
    assert r["priority"] == "Critical" and "hazard" in r["reason"]


def test_minor_issue_is_low():
    assert assess("Faded paint", "The paint on the wall looks faded.", "Other")["priority"] == "Low"


def test_related_reports_raise_score():
    args = ("Pothole", "A pothole on the street.", ROAD)
    assert assess(*args, related_count=2)["score"] > assess(*args)["score"]


def test_ai_suggestion_is_explained():
    r = assess("Faded paint", "Paint is faded.", "Other", ai_priority="High")
    assert r["priority"] == "High" and "AI analysis" in r["reason"]


def test_many_minor_signals_never_reach_critical():
    r = assess("Pothole near market", "Pothole causes skids again near the school.", ROAD,
               related_count=5)
    assert r["priority"] == "High"
