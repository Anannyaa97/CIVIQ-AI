"""Animated stat cards and report ticker, built only from database records."""
import html

import pandas as pd
import streamlit as st

from services.validation import redact


def _weekly(created: pd.Series, weeks: int = 8) -> list[int]:
    if created.empty:
        return [0] * weeks
    age = (pd.Timestamp.now(tz="UTC") - created).dt.days.clip(lower=0) // 7
    return [int((age == w).sum()) for w in range(weeks - 1, -1, -1)]


def metric_row(m: dict, df: pd.DataFrame):
    urgent = df["is_open"] & df["priority"].isin(["High", "Critical"])
    cards = [
        ("Total reports", m["total"], "", df["created"]),
        ("Open", m["open"], "", df[df["is_open"]]["created"]),
        ("Open high priority", m["high"], "", df[urgent]["created"]),
        ("Resolved", m["resolved"], "", df[df["status"] == "Resolved"]["created"]),
        ("Resolution rate", round(m["rate"] * 100), "%", None),
    ]
    out = []
    for label, value, unit, series in cards:
        if series is None:
            extra = (f'<div class="spark" style="align-items:center"><i style="height:8px;flex:'
                     f'{value}"></i><b style="flex:{100 - value};height:8px;background:#23475A">'
                     '</b></div><small>of actionable reports</small>')
        else:
            counts = _weekly(series)
            top = max(counts) or 1
            bars = "".join(f'<i style="height:{max(8, n / top * 100):.0f}%;'
                           f'animation-delay:{i * .08:.2f}s"></i>' for i, n in enumerate(counts))
            extra = f'<div class="spark">{bars}</div><small>8-week trend</small>'
        out.append(f'<div class="kpi"><small>{label}</small>'
                   f'<div class="num"><span class="count" style="--to:{value};--unit:\'{unit}\'" '
                   f'role="img" aria-label="{value}{unit}"></span></div>{extra}</div>')
    st.markdown(f'<div class="grid">{"".join(out)}</div>', unsafe_allow_html=True)


def ticker(df: pd.DataFrame):
    items = "".join(
        f"<span><b>{r.id}</b> {html.escape(redact(r.title)).replace('$', '&#36;')} · "
        f"{r.priority} · {r.status}</span>" for r in df.head(8).itertuples())
    st.markdown('<div class="live"><span class="dot"></span><b>Latest reports</b>'
                f'<div class="track"><div>{items}{items}</div></div></div>',
                unsafe_allow_html=True)
