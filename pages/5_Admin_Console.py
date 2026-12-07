import hmac

import streamlit as st

import config
from components import issue_view
from components.branding import get_db, page_header, safe
from services import insight_service as insights

db = get_db()
page_header("Admin Console", "Demo administrator workspace. Not a real government login.")

if not st.session_state.get("admin"):
    if config.admin_password() == config.DEFAULT_ADMIN_PASSWORD:
        st.info(f"DEMO ACCOUNT: password is `{config.DEFAULT_ADMIN_PASSWORD}`. "
                "Set ADMIN_PASSWORD before any public deployment.")
    with st.form("login"):
        name = st.text_input("Your name (recorded in the audit trail)", value="Demo Admin",
                             max_chars=40)
        password = st.text_input("Demo password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            if hmac.compare_digest(password.encode(), config.admin_password().encode()):
                st.session_state.admin = f"{name.strip() or 'Demo Admin'} (demo)"
                st.rerun()
            st.error("Incorrect password.")
    st.stop()

admin = st.session_state.admin
a, b = st.columns([4, 1])
a.caption(f"Signed in as {safe(admin)}")
if b.button("Sign out"):
    del st.session_state.admin
    st.rerun()
if flash := st.session_state.pop("flash", None):
    st.success(flash)

df = insights.frame(db.list_issues())
if df.empty:
    st.info("No reports yet.")
    st.stop()

c1, c2, c3 = st.columns(3)
search = c1.text_input("Search")
status_filter = c2.multiselect("Status", config.STATUSES, key="a_status")
prio_filter = c3.multiselect("Priority", config.PRIORITIES, key="a_prio")
view = df
if search:
    view = view[(view["id"] + " " + view["title"] + " " + view["location"])
                .str.contains(search, case=False, regex=False)]
if status_filter:
    view = view[view["status"].isin(status_filter)]
if prio_filter:
    view = view[view["priority"].isin(prio_filter)]
st.dataframe(view[["id", "title", "category", "priority", "status", "assigned_department",
                   "location"]], hide_index=True, width="stretch", height=260)
if view.empty:
    st.stop()

ids = view["id"].tolist()
titles = dict(zip(df["id"], df["title"]))
if st.session_state.get("admin_issue") not in ids:
    st.session_state.pop("admin_issue", None)
chosen = st.selectbox("Manage issue", ids, key="admin_issue",
                      format_func=lambda i: f"{i} · {titles[i]}")
issue = db.get_issue(chosen)


def run(action, message):
    try:
        action()
    except ValueError as exc:
        st.error(str(exc))
    else:
        st.session_state.flash = message
        st.rerun()


status_tab, edit_tab, dup_tab, notes_tab, detail_tab = st.tabs(
    ["Status", "Classify and assign", "Duplicates", "Notes and audit", "Full detail"])

with status_tab:
    st.markdown(f"Current status: **{issue['status']}**")
    with st.form(f"status-{chosen}", clear_on_submit=True):
        options = [s for s in config.STATUSES if s != issue["status"]]
        flow = config.STATUSES[:5]
        position = flow.index(issue["status"]) + 1 if issue["status"] in flow[:-1] else None
        default = options.index(flow[position]) if position else 0
        new = st.selectbox("New status", options, index=default)
        note = st.text_input("Public note or reason (visible to citizens)", max_chars=500)
        sure = st.checkbox("I confirm this status change")
        if st.form_submit_button("Update status", type="primary"):
            if not sure:
                st.error("Tick the confirmation box first.")
            else:
                run(lambda: db.update_status(chosen, new, admin, note),
                    f"{chosen} is now {new}.")

with edit_tab:
    st.caption(f"AI/rule suggestion: {issue['ai_category']}, {issue['ai_priority']}. "
               f"Assessed recommendation: {issue['recommended_priority']}.")
    category = st.selectbox("Category", config.CATEGORIES,
                            index=config.CATEGORIES.index(issue["category"]), key=f"c-{chosen}")
    if st.button("Save category", disabled=category == issue["category"]):
        run(lambda: db.update_field(chosen, "category", category, admin), "Category updated.")
    options = config.PRIORITIES
    current = issue["admin_priority"] or issue["recommended_priority"]
    priority = st.selectbox("Final priority", options, index=options.index(current),
                            key=f"p-{chosen}")
    reason = st.text_input("Reason for override (required, internal)", key=f"r-{chosen}")
    if st.button("Save priority override"):
        run(lambda: db.update_field(chosen, "admin_priority", priority, admin, reason),
            "Priority override recorded.")
    team = st.selectbox("Team (prototype label, no real department is notified)",
                        config.DEPARTMENTS, key=f"d-{chosen}",
                        index=config.DEPARTMENTS.index(issue["assigned_department"]))
    if st.button("Save team", disabled=team == issue["assigned_department"]):
        run(lambda: db.update_field(chosen, "assigned_department", team, admin), "Team saved.")

with dup_tab:
    matches = db.matches(chosen)
    if not matches:
        st.caption("No similar reports detected for this issue.")
    for m in matches:
        other = m["matched_id"] if m["source_id"] == chosen else m["source_id"]
        with st.container(border=True):
            st.markdown(f"**{other}** {safe(titles[other])} · score {m['score']:.0%} · "
                        f"review: **{m['review_status']}**")
            x, y, _ = st.columns([1, 1, 3])
            for column, label, decision in ((x, "Confirm match", "Confirmed"),
                                            (y, "Reject match", "Rejected")):
                if column.button(label, key=f"{decision}-{m['source_id']}-{m['matched_id']}",
                                 disabled=m["review_status"] == decision):
                    run(lambda: db.review_match(m["source_id"], m["matched_id"], decision, admin),
                        f"Match {decision.lower()}.")
    if matches:
        st.caption("Confirming records your judgement only. Nothing is merged or deleted. "
                   "Use the Status tab to mark a report as Duplicate.")

with notes_tab:
    with st.form(f"note-{chosen}", clear_on_submit=True):
        note = st.text_area("Internal note (never public)", max_chars=1000)
        if st.form_submit_button("Add note"):
            run(lambda: db.add_note(chosen, note, admin), "Note added.")
    for n in db.notes(chosen):
        st.markdown(f"- {issue_view.when(n['timestamp'])} · {safe(n['author'])} · "
                    f"{n['kind']}: {safe(n['note'])}")
    st.markdown("**Status audit trail**")
    for h in db.history(chosen):
        st.markdown(f"- {issue_view.when(h['timestamp'])} · {safe(h['changed_by'])} · "
                    f"{h['previous_status'] or 'new'} to {h['new_status']} · {safe(h['note'])}")

with detail_tab:
    st.markdown(f"**Contact (private):** {safe(issue['contact']) or 'not provided'}")
    issue_view.detail(db, issue, public=False)
