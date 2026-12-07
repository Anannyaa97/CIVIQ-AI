import html
import re

import folium
from folium.plugins import HeatMap, MarkerCluster
from streamlit_folium import st_folium
import streamlit as st

# Colour and letter together, so priority does not rely on colour alone.
STYLE = {"Low": ("#3F6475", "L"), "Medium": ("#14606E", "M"),
         "High": ("#2DD4BF", "H"), "Critical": ("#E6FFFB", "C")}

def issue_map(df, key="map", heat=False, height=450):
    """Plots only stored coordinates. Returns the clicked issue ID, if any."""
    if df.empty or not {"latitude", "longitude"} <= set(df):
        st.info("No reports to map yet.")
        return None
    points = df.dropna(subset=["latitude", "longitude"])
    missing = len(df) - len(points)
    if points.empty:
        st.info("None of these reports has coordinates, so there is nothing to map.")
        return None
    fmap = folium.Map(location=[points["latitude"].mean(), points["longitude"].mean()],
                      zoom_start=14, tiles="OpenStreetMap")
    # Darken the standard tiles to match the theme; markers are unaffected.
    fmap.get_root().header.add_child(folium.Element(
        "<style>.leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.9) "
        "saturate(.5)}.leaflet-container{background:#0E2233}</style>"))
    if heat:
        HeatMap(points[["latitude", "longitude"]].values.tolist(), radius=30, blur=22).add_to(fmap)
    cluster = MarkerCluster(disableClusteringAtZoom=18).add_to(fmap)
    for r in points.itertuples():
        color, letter = STYLE[r.priority]
        text = "#172B3A" if r.priority in ("High", "Critical") else "#FFFFFF"
        icon = folium.DivIcon(
            icon_size=(26, 26), icon_anchor=(13, 13),
            html=f'<div style="background:{color};color:{text};width:24px;height:24px;'
                 'border-radius:50%;border:2px solid #fff;text-align:center;line-height:20px;'
                 f'font:700 12px sans-serif;box-shadow:0 0 12px 3px {color}">{letter}</div>')
        sample = " (sample data)" if r.is_demo else ""
        popup = (f"<b>{html.escape(r.id)}</b>{sample}<br>{html.escape(r.title)}<br>"
                 f"{html.escape(r.category)}<br>Priority: {r.priority} | {r.status}")
        folium.Marker([r.latitude, r.longitude], icon=icon,
                      tooltip=f"{r.id} | {r.category} | {r.priority}",
                      popup=folium.Popup(popup.replace("`", "'"), max_width=260)).add_to(cluster)
    if len(points) > 1:
        fmap.fit_bounds([[points.latitude.min(), points.longitude.min()],
                         [points.latitude.max(), points.longitude.max()]], max_zoom=16)
    state = st_folium(fmap, key=key, height=height, use_container_width=True,
                      returned_objects=["last_object_clicked_tooltip"])
    st.caption("Markers: C critical, H high, M medium, L low."
               + (f" {missing} report(s) without coordinates are not shown." if missing else ""))
    tip = (state or {}).get("last_object_clicked_tooltip")
    found = re.search(r"CIV-[A-Z0-9-]+", tip or "")
    return found.group(0) if found else None
