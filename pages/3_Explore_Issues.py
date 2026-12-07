import math

import streamlit as st

import config
from components import issue_view, maps
from components.branding import badge, get_db, page_header, safe, sample_notice
from services import insight_service as insights
from services.validation import redact

PAGE = 10
db = get_db()
page_header("Explore Issues", "Search public reports, see them on the map, or track one by ID.")
df = insights.frame(db.list_issues())
browse, track = st.tabs(["Browse and map", "Track by ID"])

with track:
    query = st.text_input("Issue ID", placeholder="CIV-1A2B3C4D", key="track_id")
    if query:
        issue = db.get_issue(query)
        if not issue:
            st.error("No issue found with that ID. Check it and try again.")
        else:
            priority = issue["admin_priority"] or issue["recommended_priority"]
            st.subheader(safe(redact(issue["title"])))
            st.markdown(badge(issue["status"]) + badge(f"{priority} priority", f"p-{priority}")
                        + badge(issue["category"]), unsafe_allow_html=True)
            st.caption(f"Submitted {issue_view.when(issue['created_at'])}. Priority is an "
                       "assessment of the report text, not a verification.")
            if issue["resolution_note"]:
                st.success("Closing note: " + safe(redact(issue["resolution_note"])))
            st.markdown("#### Public status timeline")
            issue_view.timeline(db, issue["id"])

with browse:
    if df.empty:
        st.info("No reports yet. Load demo data from Overview or submit a report.")
        st.stop()
    sample_notice(df)
    text = st.text_input("Search title, description or ID")
    c1, c2, c3 = st.columns(3)
    cats = c1.multiselect("Category", config.CATEGORIES)
    prios = c2.multiselect("Priority", config.PRIORITIES)
    stats = c3.multiselect("Status", config.STATUSES)
    c4, c5, c6 = st.columns(3)
    place = c4.text_input("Location contains")
    ai_cats = c5.multiselect("Suggested category (AI or rules)", config.CATEGORIES)
    dates = c6.date_input("Date range (UTC)", value=())

    view = df
    if text:
        blob = view["id"] + " " + view["title"] + " " + view["description"]
        view = view[blob.str.contains(text, case=False, regex=False)]
    for column, chosen in (("category", cats), ("priority", prios), ("status", stats),
                           ("ai_category", ai_cats)):
        if chosen:
            view = view[view[column].isin(chosen)]
    if place:
        view = view[view["location"].str.contains(place, case=False, regex=False)]
    if len(dates) == 2:
        day = view["created"].dt.date
        view = view[(day >= dates[0]) & (day <= dates[1])]

    st.markdown(f"**{len(view)} report(s)**")
    if view.empty:
        st.info("No reports match these filters.")
        st.stop()
    heat = st.toggle("Show hotspot heat layer", value=True)
    clicked = maps.issue_map(view, key="explore-map", heat=heat)

    pages = math.ceil(len(view) / PAGE)
    number = st.number_input("Page", 1, pages, 1) if pages > 1 else 1
    table = view.iloc[(number - 1) * PAGE:number * PAGE]
    st.dataframe(
        table.assign(title=table["title"].map(redact), location=table["location"].map(redact),
                     submitted=table["created"].dt.strftime("%Y-%m-%d"))
        [["id", "title", "category", "priority", "status", "location", "submitted"]],
        hide_index=True, width="stretch")

    ids = view["id"].tolist()
    if clicked in ids and clicked != st.session_state.get("last_click"):
        st.session_state.last_click = clicked
        st.session_state.detail_id = clicked
    if st.session_state.get("detail_id") not in ids:
        st.session_state.pop("detail_id", None)
    labels = dict(zip(view["id"], view["title"].map(redact)))
    chosen = st.selectbox("Issue details", ids, format_func=lambda i: f"{i} · {labels[i]}",
                          key="detail_id")
    with st.container(border=True, key="glass-detail"):
        issue_view.detail(db, db.get_issue(chosen))
