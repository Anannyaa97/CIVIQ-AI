"""Shared issue detail. Public mode never shows contact details or internal notes."""
import json

import streamlit as st

from components.branding import badge, safe, source_label
from services.validation import redact


def when(ts: str) -> str:
    return ts.replace("T", " ")[:16] + " UTC"


def timeline(db, issue_id: str):
    for h in db.history(issue_id):
        actor = "Citizen report" if h["previous_status"] is None else "Demo administrator"
        note = f": {safe(redact(h['note']))}" if h["note"] else ""
        st.markdown(f"- **{h['new_status']}** · {when(h['timestamp'])} · {actor}{note}")


def detail(db, issue: dict, public: bool = True):
    clean = redact if public else (lambda s: s)
    priority = issue["admin_priority"] or issue["recommended_priority"]
    analysis = json.loads(issue["analysis_json"])
    st.subheader(safe(clean(issue["title"])))
    st.markdown(
        badge(issue["id"]) + badge(f"{priority} priority", f"p-{priority}")
        + badge(issue["status"]) + badge(issue["category"])
        + (badge("Sample data") if issue["is_demo"] else ""), unsafe_allow_html=True)
    st.write(safe(clean(issue["description"])))
    coords = (f" ({issue['latitude']:.5f}, {issue['longitude']:.5f})"
              if issue["latitude"] is not None else " (no coordinates)")
    st.caption(f"Location: {safe(clean(issue['location']))}{coords} · "
               f"Submitted {when(issue['created_at'])} · Team: {issue['assigned_department']} "
               "(prototype label only)")
    image = db.get_image(issue["id"])
    if image:
        st.image(image, width=420, caption="Photo submitted with the report")

    st.markdown("#### Analysis and recommendation")
    source_label(analysis)
    a, b = st.columns(2)
    a.markdown(f"**Summary:** {safe(clean(analysis['summary']))}")
    a.markdown(f"**Main problem:** {safe(clean(analysis['main_problem']))}")
    a.markdown(f"**Severity:** {safe(analysis['severity'])}")
    a.markdown(f"**Potential public impact:** {safe(analysis['public_impact'])}")
    a.markdown(f"**Keywords:** {safe(', '.join(analysis['keywords'])) or 'none'}")
    b.markdown(f"**Suggested category:** {analysis['category']}")
    b.markdown(f"**Suggested priority:** {analysis['priority']}. {safe(analysis['priority_reason'])}")
    b.markdown(f"**Suggested team:** {safe(analysis['department'])}")
    b.markdown(f"**Recommended next action:** {safe(analysis['next_action'])}")
    b.markdown(f"**Needs human review:** {'Yes' if analysis['needs_human_review'] else 'No'}")
    st.markdown(f"**Priority assessment:** {safe(issue['priority_reason'])}")
    if issue["admin_priority"]:
        st.markdown(f"**Administrator's final priority:** {issue['admin_priority']}")

    st.markdown("#### Possible duplicates and related reports")
    matches = db.matches(issue["id"])
    if not matches:
        st.caption("No similar reports detected.")
    for m in matches:
        other = db.get_issue(m["matched_id"] if m["source_id"] == issue["id"] else m["source_id"])
        dist = f", {m['distance_m']:.0f} m apart" if m["distance_m"] is not None else ""
        kind = "keyword fallback" if m["method"] == "keyword" else "semantic embedding"
        st.markdown(f"- **{other['id']}** {safe(clean(other['title']))} · score {m['score']:.0%} "
                    f"({kind}{dist}) · {other['category']} · {safe(clean(other['location']))} · "
                    f"{other['status']} · review: {m['review_status']}")
    if matches:
        st.caption("Similarity does not prove two reports refer to the same incident.")

    st.markdown("#### Status history")
    timeline(db, issue["id"])
