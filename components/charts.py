import plotly.express as px
import streamlit as st

import config

PRIORITY_COLORS = {"Low": "#3F6475", "Medium": "#1E8C99", "High": "#2DD4BF",
                   "Critical": "#E6FFFB"}

TEALS = ["#5EEAD4", "#2DD4BF", "#22B8C2", "#1E9DB0", "#1B8399", "#4F8FA6", "#7FA8BC", "#B4CDD6"]


def _show(fig, key):
    legend = any(t.type == "pie" for t in fig.data)
    fig.update_layout(margin=dict(l=8, r=8, t=44, b=8), height=320, showlegend=legend,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color="#EAF6F8"), transition_duration=600, xaxis_title=None, yaxis_title=None)
    fig.update_layout(title_x=0.02)
    fig.update_xaxes(gridcolor="rgba(255,255,255,.10)", automargin=True)
    fig.update_yaxes(gridcolor="rgba(255,255,255,.10)", automargin=True)
    st.plotly_chart(fig, theme=None, width="stretch", key=key, config={"displayModeBar": False})


def bar(df, column, title, order=None, colors=None, horizontal=False, key=None):
    counts = df[column].value_counts()
    if order:
        counts = counts.reindex(order, fill_value=0)
    data = counts.rename_axis("label").reset_index(name="Reports")
    kwargs = {"color": "label", "color_discrete_map": colors} if colors else {
        "color_discrete_sequence": ["#2DD4BF"]}
    if horizontal:
        fig = px.bar(data.sort_values("Reports"), x="Reports", y="label", orientation="h",
                     title=title, **kwargs)
    else:
        fig = px.bar(data, x="label", y="Reports", title=title, **kwargs)
    _show(fig, key or f"bar-{column}")


def categories(df, key="cat"):
    bar(df, "category", "Reports by category", horizontal=True, key=key)


def statuses(df, key="status"):
    data = df["status"].value_counts().rename_axis("label").reset_index(name="Reports")
    fig = px.pie(data, names="label", values="Reports", hole=0.62, title="Status distribution",
                 color_discrete_sequence=TEALS)
    fig.update_traces(textinfo="value", marker=dict(line=dict(color="#0E2233", width=3)))
    _show(fig, key)


def priorities(df, key="prio"):
    bar(df, "priority", "Priority distribution (assessed or admin-set)",
        order=config.PRIORITIES, colors=PRIORITY_COLORS, key=key)


def trend(df, key="trend"):
    weekly = (df.set_index("created").resample("W").size().rename("Reports").reset_index())
    fig = px.line(weekly, x="created", y="Reports", title="Reports per week", markers=True,
                  color_discrete_sequence=["#2DD4BF"])
    _show(fig, key)
