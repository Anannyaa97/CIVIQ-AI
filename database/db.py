"""All SQL lives here. Swap this class to move to Supabase/PostgreSQL."""
import hashlib
import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import config

SCHEMA_VERSION = 1
SCHEMA = Path(__file__).with_name("schema.sql")
EDITABLE = {"category", "admin_priority", "assigned_department"}


class DuplicateSubmission(Exception):
    def __init__(self, issue_id: str):
        super().__init__(f"Already submitted as {issue_id}")
        self.issue_id = issue_id


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(title: str, description: str, location: str) -> str:
    raw = "|".join(" ".join(s.lower().split()) for s in (title, description, location))
    return hashlib.sha256(raw.encode()).hexdigest()


class Database:
    def __init__(self, path: str | None = None):
        self.path = path or config.db_path()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.init()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def init(self):
        with self.connect() as c:
            version = c.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise RuntimeError("Database was created by a newer version of CIVIQ AI.")
            c.executescript(SCHEMA.read_text())
            c.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def _rows(self, sql, params=()):
        with self.connect() as c:
            return [dict(r) for r in c.execute(sql, params).fetchall()]

    # ---- issues ----
    def insert_issue(self, data: dict, image: bytes | None = None,
                     block_resubmit_minutes: int = 10) -> str:
        issue_id = data.get("id") or f"CIV-{secrets.token_hex(4).upper()}"
        created = data.get("created_at") or now()
        analysis = data["analysis"]
        row = {
            "id": issue_id,
            "title": data["title"], "description": data["description"],
            "category": data["category"], "location": data["location"],
            "latitude": data.get("latitude"), "longitude": data.get("longitude"),
            "contact": data.get("contact") or None,
            "status": "Submitted",
            "ai_category": analysis["category"],
            "ai_priority": analysis["priority"],
            "recommended_priority": data["recommended_priority"],
            "priority_reason": data["priority_reason"],
            "ai_summary": analysis["summary"],
            "analysis_json": json.dumps(analysis),
            "analysis_source": analysis["source"],
            "is_demo": int(data.get("is_demo", False)),
            "fingerprint": fingerprint(data["title"], data["description"], data["location"]),
            "created_at": created, "updated_at": created,
        }
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            if block_resubmit_minutes:
                since = (datetime.now(timezone.utc)
                         - timedelta(minutes=block_resubmit_minutes)).isoformat(timespec="seconds")
                hit = c.execute(
                    "SELECT id FROM issues WHERE fingerprint = ? AND created_at >= ?",
                    (row["fingerprint"], since)).fetchone()
                if hit:
                    raise DuplicateSubmission(hit["id"])
            cols = ", ".join(row)
            marks = ", ".join("?" for _ in row)
            c.execute(f"INSERT INTO issues ({cols}) VALUES ({marks})", tuple(row.values()))
            if image:
                c.execute("INSERT INTO issue_images VALUES (?, ?)", (issue_id, image))
            c.execute(
                "INSERT INTO status_history (issue_id, previous_status, new_status,"
                " changed_by, timestamp, note) VALUES (?, NULL, 'Submitted', ?, ?, ?)",
                (issue_id, "Citizen report", created, "Report received"))
        return issue_id

    def get_issue(self, issue_id: str):
        rows = self._rows("SELECT * FROM issues WHERE id = ?", (issue_id.strip().upper(),))
        return rows[0] if rows else None

    def list_issues(self):
        return self._rows(
            "SELECT i.*, COALESCE(admin_priority, recommended_priority) AS priority,"
            " EXISTS(SELECT 1 FROM issue_images m WHERE m.issue_id = i.id) AS has_image"
            " FROM issues i ORDER BY created_at DESC")

    def get_image(self, issue_id: str):
        rows = self._rows("SELECT image FROM issue_images WHERE issue_id = ?", (issue_id,))
        return rows[0]["image"] if rows else None

    # ---- admin actions ----
    def update_status(self, issue_id: str, new_status: str, admin: str,
                      note: str = "", timestamp: str | None = None):
        if new_status not in config.STATUSES:
            raise ValueError("Unknown status.")
        note = note.strip()
        if new_status in ("Rejected", "Duplicate") and not note:
            raise ValueError(f"A reason is required to mark an issue {new_status}.")
        ts = timestamp or now()
        with self.connect() as c:
            row = c.execute("SELECT status, resolution_note FROM issues WHERE id = ?",
                            (issue_id,)).fetchone()
            if not row:
                raise ValueError("Issue not found.")
            if row["status"] == new_status:
                raise ValueError("The issue already has that status.")
            closing = new_status in config.CLOSED_STATUSES
            c.execute("UPDATE issues SET status = ?, resolution_note = ?, updated_at = ?"
                      " WHERE id = ?", (new_status, note if closing else None, ts, issue_id))
            c.execute(
                "INSERT INTO status_history (issue_id, previous_status, new_status,"
                " changed_by, timestamp, note) VALUES (?, ?, ?, ?, ?, ?)",
                (issue_id, row["status"], new_status, admin, ts, note))

    def update_field(self, issue_id: str, field: str, value, admin: str, reason: str = ""):
        if field not in EDITABLE:
            raise ValueError("Field cannot be edited.")
        allowed = {"category": config.CATEGORIES,
                   "admin_priority": config.PRIORITIES + [None],
                   "assigned_department": config.DEPARTMENTS}[field]
        if value not in allowed:
            raise ValueError("Invalid value.")
        if field == "admin_priority" and not reason.strip():
            raise ValueError("A reason is required to change the priority.")
        with self.connect() as c:
            row = c.execute(f"SELECT {field} FROM issues WHERE id = ?", (issue_id,)).fetchone()
            if not row:
                raise ValueError("Issue not found.")
            c.execute(f"UPDATE issues SET {field} = ?, updated_at = ? WHERE id = ?",
                      (value, now(), issue_id))
            text = f"{field}: {row[0] or 'not set'} -> {value or 'not set'}"
            if reason.strip():
                text += f". Reason: {reason.strip()}"
            c.execute("INSERT INTO admin_notes (issue_id, kind, note, author, timestamp)"
                      " VALUES (?, 'audit', ?, ?, ?)", (issue_id, text, admin, now()))

    def add_note(self, issue_id: str, note: str, author: str):
        if not note.strip():
            raise ValueError("Note is empty.")
        with self.connect() as c:
            c.execute("INSERT INTO admin_notes (issue_id, kind, note, author, timestamp)"
                      " VALUES (?, 'note', ?, ?, ?)", (issue_id, note.strip()[:1000], author, now()))

    def notes(self, issue_id: str):
        return self._rows("SELECT * FROM admin_notes WHERE issue_id = ? ORDER BY seq", (issue_id,))

    def history(self, issue_id: str):
        return self._rows("SELECT * FROM status_history WHERE issue_id = ? ORDER BY seq",
                          (issue_id,))

    # ---- embeddings and duplicates ----
    def save_embedding(self, issue_id: str, model: str, vector):
        with self.connect() as c:
            c.execute("INSERT OR REPLACE INTO issue_embeddings VALUES (?, ?, ?)",
                      (issue_id, model, json.dumps(vector)))

    def embeddings(self, model: str) -> dict:
        rows = self._rows("SELECT issue_id, embedding FROM issue_embeddings WHERE model = ?",
                          (model,))
        return {r["issue_id"]: json.loads(r["embedding"]) for r in rows}

    def save_match(self, source_id, matched_id, score, text_score, distance_m, method):
        with self.connect() as c:
            c.execute("INSERT OR IGNORE INTO duplicate_matches (source_id, matched_id, score,"
                      " text_score, distance_m, method) VALUES (?, ?, ?, ?, ?, ?)",
                      (source_id, matched_id, score, text_score, distance_m, method))

    def matches(self, issue_id: str | None = None):
        if issue_id is None:
            return self._rows("SELECT * FROM duplicate_matches ORDER BY score DESC")
        return self._rows(
            "SELECT * FROM duplicate_matches WHERE source_id = ? OR matched_id = ?"
            " ORDER BY score DESC", (issue_id, issue_id))

    def review_match(self, source_id: str, matched_id: str, decision: str, admin: str):
        if decision not in ("Confirmed", "Rejected"):
            raise ValueError("Invalid decision.")
        with self.connect() as c:
            c.execute("UPDATE duplicate_matches SET review_status = ?, reviewed_by = ?,"
                      " reviewed_at = ? WHERE source_id = ? AND matched_id = ?",
                      (decision, admin, now(), source_id, matched_id))

    # ---- cache and demo ----
    def cache_get(self, key: str):
        rows = self._rows("SELECT value FROM analysis_cache WHERE key = ?", (key,))
        return json.loads(rows[0]["value"]) if rows else None

    def cache_set(self, key: str, value):
        with self.connect() as c:
            c.execute("INSERT OR REPLACE INTO analysis_cache VALUES (?, ?)",
                      (key, json.dumps(value)))

    def count_demo(self) -> int:
        return self._rows("SELECT COUNT(*) AS n FROM issues WHERE is_demo = 1")[0]["n"]

    def delete_demo(self) -> int:
        """Removes only sample records; user-submitted reports are kept."""
        with self.connect() as c:
            return c.execute("DELETE FROM issues WHERE is_demo = 1").rowcount
