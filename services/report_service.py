"""Submission pipeline: validate -> analyse -> find duplicates -> assess -> save."""
from services import ai_service, duplicate_service, priority_service
from services.validation import process_image, validate_report


class ValidationError(Exception):
    def __init__(self, errors):
        super().__init__(" ".join(errors))
        self.errors = errors


def submit_report(db, *, title, description, location, category=None, latitude=None,
                  longitude=None, contact="", image=None, consent=False,
                  is_demo=False, created_at=None, block_resubmit_minutes=10):
    errors = validate_report(title, description, location)
    if errors:
        raise ValidationError(errors)
    title, description, location = title.strip(), description.strip(), location.strip()
    processed = None
    if image:
        try:
            processed = process_image(image)
        except ValueError as exc:
            raise ValidationError([str(exc)]) from None

    analysis = ai_service.analyze(title, description, location, category,
                                  db=db, consent=consent)
    draft = {"title": title, "description": description, "location": location,
             "category": category or analysis["category"],
             "latitude": latitude, "longitude": longitude}
    matches, vector, method = duplicate_service.find_matches(db, draft)
    ai_priority = analysis["priority"] if analysis["source"] != ai_service.RULES else None
    assessment = priority_service.assess(title, description, draft["category"], location,
                                         len(matches), ai_priority)
    issue_id = db.insert_issue(
        {**draft, "contact": contact.strip()[:120], "analysis": analysis,
         "recommended_priority": assessment["priority"],
         "priority_reason": assessment["reason"], "is_demo": is_demo,
         "created_at": created_at},
        processed, block_resubmit_minutes)
    db.save_embedding(issue_id, method, vector)
    for m in matches:
        db.save_match(issue_id, m["id"], m["score"], m["text_score"], m["distance_m"], m["method"])
    return {"id": issue_id, "analysis": analysis, "assessment": assessment, "matches": matches,
            "category": draft["category"]}
