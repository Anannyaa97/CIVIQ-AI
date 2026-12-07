import pytest

from database.db import Database, DuplicateSubmission
from database.demo_data import REPORTS, load_demo
from services.report_service import submit_report


def test_create_insert_and_reopen(db, report):
    issue_id = submit_report(db, **report)["id"]
    assert Database(db.path).get_issue(issue_id.lower())["title"] == report["title"]
    assert db.history(issue_id)[0]["new_status"] == "Submitted"


def test_resubmission_blocked(db, report):
    submit_report(db, **report)
    with pytest.raises(DuplicateSubmission):
        submit_report(db, **report)


def test_status_updates_and_history(db, report):
    issue_id = submit_report(db, **report)["id"]
    db.update_status(issue_id, "Under Review", "Admin (demo)")
    last = db.history(issue_id)[-1]
    assert (last["previous_status"], last["new_status"], last["changed_by"]) == (
        "Submitted", "Under Review", "Admin (demo)")
    with pytest.raises(ValueError):
        db.update_status(issue_id, "Rejected", "Admin")  # needs a reason
    with pytest.raises(ValueError):
        db.update_status(issue_id, "Nonsense", "Admin")


def test_override_keeps_recommendation_and_is_audited(db, report):
    issue_id = submit_report(db, **report)["id"]
    before = db.get_issue(issue_id)["recommended_priority"]
    with pytest.raises(ValueError):
        db.update_field(issue_id, "admin_priority", "Low", "Admin", "")
    db.update_field(issue_id, "admin_priority", "Low", "Admin", "Checked photo")
    issue = db.get_issue(issue_id)
    assert (issue["admin_priority"], issue["recommended_priority"]) == ("Low", before)
    assert "Checked photo" in db.notes(issue_id)[0]["note"]


def test_demo_load_and_delete_keep_user_data(db, report):
    mine = submit_report(db, **report)["id"]
    assert load_demo(db) == len(REPORTS)
    assert load_demo(db) == 0
    assert db.delete_demo() == len(REPORTS)
    assert [i["id"] for i in db.list_issues()] == [mine]
