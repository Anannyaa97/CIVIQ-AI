import streamlit as st

from components import charts, maps
from components.branding import get_db, hero, safe, sample_notice
from components.metrics import metric_row, ticker
from database.demo_data import load_demo
from services import insight_service as insights
from services.validation import redact

db = get_db()
hero()
df = insights.frame(db.list_issues())

if df.empty:
    st.info("No reports yet. Submit the first one, or load fictional sample data to explore.")
    if st.button("Load Demo Data", type="primary"):
        with st.spinner("Creating sample reports..."):
            load_demo(db)
        st.rerun()
    st.stop()

sample_notice(df)
@st.fragment(run_every=30)
def live_panel():
    """Re-reads the database every 30 seconds so new reports appear on their own."""
    current = insights.frame(db.list_issues())
    if not current.empty:
        ticker(current)
        metric_row(insights.metrics(current), current)


live_panel()

st.subheader("Civic insight")
found = insights.observations(df, db.matches())
if found:
    st.markdown(f"**Observed pattern:** {safe(found[0]['observed'])}  \n"
                f"**Suggested action (rule-based):** {found[0]['action']}")
    st.caption("See Civic Intelligence for all patterns and the optional AI summary.")
else:
    st.caption("No repeated patterns in the current records.")

left, right = st.columns(2)
with left:
    charts.categories(df)
    charts.priorities(df)
with right:
    charts.statuses(df)
    st.markdown("**Recent submissions**")
    for r in df.head(6).itertuples():
        st.markdown(f"- `{r.id}` {safe(redact(r.title))} · {r.priority} · {r.status}")

st.subheader("Where reports are coming from")
maps.issue_map(df, key="overview-map", height=400)

if db.count_demo():
    with st.expander("Demo data controls"):
        confirm = st.checkbox("I understand this deletes the sample reports and any changes to them")
        if st.button("Reset Demo Data", disabled=not confirm):
            db.delete_demo()
            load_demo(db)
            st.rerun()
        if st.button("Remove Demo Data", disabled=not confirm):
            db.delete_demo()
            st.rerun()
        st.caption("Reports you submitted yourself are never deleted by these buttons.")
else:
    if st.button("Load Demo Data"):
        load_demo(db)
        st.rerun()
