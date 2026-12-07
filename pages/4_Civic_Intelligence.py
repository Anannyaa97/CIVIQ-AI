import streamlit as st

from components import charts, maps
from components.branding import get_db, page_header, safe, sample_notice
from services import ai_service, duplicate_service
from services import insight_service as insights
from services.validation import redact

db = get_db()
page_header("Civic Intelligence", "Patterns across reports, with suggested next steps.")
df = insights.frame(db.list_issues())
if df.empty:
    st.info("No data yet. Load demo data from Overview or submit a report.")
    st.stop()
sample_notice(df)
matches = db.matches()
titles = dict(zip(df["id"], df["title"].map(redact)))


def listing(ids):
    for i in ids:
        st.markdown(f"- `{i}` {safe(titles[i])}")


st.subheader("Observed patterns and suggested actions")
st.caption("Computed directly from database records. Actions are rule-based suggestions.")
for n, o in enumerate(insights.observations(df, matches)):
    with st.container(border=True, key=f"glass-{n}"):
        st.markdown(f"**Observed:** {safe(o['observed'])}  \n**Suggested action:** {o['action']}")
        with st.expander(f"Reports behind this ({len(o['ids'])})"):
            listing(o["ids"])

st.subheader("AI interpretation of the dataset")
if not ai_service.is_configured():
    st.info("Add a Gemini API key to enable an AI-written summary. The patterns above are "
            "not AI-generated.")
elif st.button("Generate AI summary", type="primary"):
    with st.spinner("Asking Gemini (aggregate counts only)..."):
        result = ai_service.summarize(insights.stats_payload(df), db=db)
    if result is None:
        st.error("The AI summary is unavailable right now. The observed patterns above still apply.")
    else:
        basis = " Based on data that includes sample records." if df["is_demo"].any() else ""
        st.caption(f"AI-generated interpretation by {result['source']}; verify before use.{basis}")
        st.write(safe(result["summary"]))
        for action in result["suggested_actions"]:
            st.markdown(f"- {safe(action)}")

left, right = st.columns(2)
with left:
    charts.categories(df, key="intel-cat")
with right:
    charts.trend(df)

st.subheader("Areas with repeated reports")
areas = insights.area_patterns(df)
if areas:
    st.dataframe([{"Area": redact(a["area"]), "Category": a["category"], "Reports": a["count"],
                   "Open": a["open"]} for a in areas], hide_index=True, width="stretch")
else:
    st.caption("No area has more than one report in the same category.")
maps.issue_map(df, key="intel-map", heat=True, height=420)

st.subheader("High-priority unresolved issues")
urgent = df[df["is_open"] & df["priority"].isin(["High", "Critical"])]
if urgent.empty:
    st.caption("None at the moment.")
else:
    st.dataframe(urgent.assign(title=urgent["title"].map(redact))
                 [["id", "title", "category", "priority", "status"]],
                 hide_index=True, width="stretch")

st.subheader("Related report clusters")
groups = duplicate_service.clusters(matches)
if not groups:
    st.caption("No related reports detected.")
for group in groups:
    with st.expander(f"{len(group)} related reports, starting {group[0]}"):
        listing(group)
