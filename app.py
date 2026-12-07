import sqlite3

import streamlit as st

st.set_page_config(page_title="CIVIQ AI", page_icon=":material/hub:", layout="wide")

from components.branding import get_db, setup  # noqa: E402

setup()
pages = [
    st.Page("pages/1_Overview.py", title="Overview", icon=":material/dashboard:", default=True),
    st.Page("pages/2_Report_an_Issue.py", title="Report an Issue", icon=":material/add_location:"),
    st.Page("pages/3_Explore_Issues.py", title="Explore Issues", icon=":material/search:"),
    st.Page("pages/4_Civic_Intelligence.py", title="Civic Intelligence", icon=":material/insights:"),
    st.Page("pages/5_Admin_Console.py", title="Admin Console", icon=":material/admin_panel_settings:"),
    st.Page("pages/6_About.py", title="About CIVIQ AI", icon=":material/info:"),
]
page = st.navigation(pages)
try:
    get_db()
    page.run()
except sqlite3.Error:
    st.error("The database could not be read or written. Check file permissions and retry.")
