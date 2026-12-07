"""Every page renders, empty and with sample data."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from database.db import Database
from database.demo_data import load_demo

PAGES = sorted((Path(__file__).resolve().parents[1] / "pages").glob("*.py"))


@pytest.mark.parametrize("seeded", [False, True])
@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem)
def test_page_renders(page, seeded, tmp_path, monkeypatch):
    import streamlit as st

    path = str(tmp_path / "app.db")
    monkeypatch.setenv("CIVIQ_DB_PATH", path)
    st.cache_resource.clear()
    if seeded:
        load_demo(Database(path))
    at = AppTest.from_file(str(page), default_timeout=30)
    if "Admin" in page.stem:
        at.session_state["admin"] = "Test (demo)"
    at.run()
    assert not at.exception
