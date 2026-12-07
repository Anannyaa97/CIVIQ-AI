"""Configuration: environment / .env locally, Streamlit secrets when deployed."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

CATEGORIES = [
    "Road Damage and Potholes", "Waste Management", "Drainage and Waterlogging",
    "Streetlight and Electricity", "Water Supply", "Public Safety",
    "Public Infrastructure", "Other",
]
PRIORITIES = ["Low", "Medium", "High", "Critical"]
STATUSES = ["Submitted", "Under Review", "Assigned", "In Progress", "Resolved",
            "Rejected", "Duplicate"]
CLOSED_STATUSES = ["Resolved", "Rejected", "Duplicate"]
DEPARTMENTS = ["Unassigned", "Roads Team", "Sanitation Team", "Drainage Team",
               "Electrical Team", "Water Team", "Safety Team", "Works Team",
               "General Desk"]

MAX_TITLE, MIN_TITLE = 120, 8
MAX_DESCRIPTION, MIN_DESCRIPTION = 2000, 20
MAX_IMAGE_MB = 5
DEFAULT_ADMIN_PASSWORD = "civiq-demo"


def get(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value:
        return value
    try:  # Streamlit secrets are optional
        import streamlit as st
        return str(st.secrets.get(name, default))
    except Exception:
        return default


def db_path() -> str:
    return get("CIVIQ_DB_PATH", str(ROOT / "data" / "civiq.db"))


def gemini_key() -> str:
    return get("GEMINI_API_KEY")


def gemini_model() -> str:
    return get("GEMINI_MODEL", "gemini-3.8-flash")


def gemini_timeout() -> int:
    return int(get("GEMINI_TIMEOUT_SECONDS", "20"))


def embedding_model() -> str:
    return get("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


def similarity_threshold(method: str) -> float:
    if method == "keyword":
        return float(get("KEYWORD_SIMILARITY_THRESHOLD", "0.50"))
    return float(get("SIMILARITY_THRESHOLD", "0.68"))


def admin_password() -> str:
    return get("ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD)
