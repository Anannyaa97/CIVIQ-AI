import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from database.db import Database  # noqa: E402
from services import embedding_service  # noqa: E402


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """No real API calls or model downloads, whatever the local .env says."""
    for name in ("GEMINI_API_KEY", "SIMILARITY_THRESHOLD", "KEYWORD_SIMILARITY_THRESHOLD"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(config, "gemini_key", lambda: "")
    monkeypatch.setattr(embedding_service, "_model", lambda: None)


@pytest.fixture
def db(tmp_path):
    return Database(str(tmp_path / "test.db"))


@pytest.fixture
def report():
    return dict(title="Large pothole on Market Road",
                description="A deep pothole on Market Road makes two wheelers skid near the stalls.",
                location="Market Road, Maple Ward", latitude=21.1462, longitude=79.0885)
