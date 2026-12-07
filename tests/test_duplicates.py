from services import duplicate_service, embedding_service
from services.report_service import submit_report


def second(report, **changes):
    return {**report, "title": "Deep pothole near market stalls",
            "description": "Pothole on Market Road beside the stalls causes two wheelers to skid.",
            **changes}


def test_similar_nearby_report_is_matched_not_merged(db, report):
    first = submit_report(db, **report)["id"]
    result = submit_report(db, **second(report))
    assert [m["id"] for m in result["matches"]] == [first]
    assert len(db.list_issues()) == 2
    assert db.matches(first)[0]["review_status"] == "Pending"


def test_unrelated_or_distant_not_matched(db, report):
    submit_report(db, **report)
    assert not submit_report(db, **second(report, latitude=21.30))["matches"]
    other = submit_report(db, title="Streetlight not working",
                          description="The streetlight outside the library is dead at night.",
                          location="Library Road")
    assert not other["matches"]


def test_review_and_clusters(db, report):
    first = submit_report(db, **report)["id"]
    new = submit_report(db, **second(report))["id"]
    assert duplicate_service.clusters(db.matches()) == [sorted([first, new])]
    db.review_match(new, first, "Rejected", "Admin")
    assert duplicate_service.clusters(db.matches()) == []


def test_semantic_path_uses_model_vectors(db, report, monkeypatch):
    class Stub:
        def encode(self, text, normalize_embeddings=True):
            return [1.0, 0.0]

    monkeypatch.setattr(embedding_service, "_model", lambda: Stub())
    submit_report(db, **report)
    match = submit_report(db, **second(report))["matches"][0]
    assert match["method"] != "keyword" and match["text_score"] == 1.0
