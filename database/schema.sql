CREATE TABLE IF NOT EXISTS issues (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    location TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    contact TEXT,
    status TEXT NOT NULL DEFAULT 'Submitted',
    ai_category TEXT,
    ai_priority TEXT,
    recommended_priority TEXT NOT NULL,
    priority_reason TEXT NOT NULL,
    admin_priority TEXT,
    ai_summary TEXT,
    analysis_json TEXT NOT NULL,
    analysis_source TEXT NOT NULL,
    assigned_department TEXT NOT NULL DEFAULT 'Unassigned',
    resolution_note TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    fingerprint TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS issue_images (
    issue_id TEXT PRIMARY KEY REFERENCES issues(id) ON DELETE CASCADE,
    image BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS issue_embeddings (
    issue_id TEXT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    model TEXT NOT NULL,
    embedding TEXT NOT NULL,
    PRIMARY KEY (issue_id, model)
);
CREATE TABLE IF NOT EXISTS duplicate_matches (
    source_id TEXT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    matched_id TEXT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    score REAL NOT NULL,
    text_score REAL NOT NULL,
    distance_m REAL,
    method TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'Pending',
    reviewed_by TEXT,
    reviewed_at TEXT,
    PRIMARY KEY (source_id, matched_id)
);
CREATE TABLE IF NOT EXISTS status_history (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id TEXT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    previous_status TEXT,
    new_status TEXT NOT NULL,
    changed_by TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    note TEXT
);
-- Internal notes and the audit trail of admin edits. Never shown publicly.
CREATE TABLE IF NOT EXISTS admin_notes (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id TEXT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'note',
    note TEXT NOT NULL,
    author TEXT NOT NULL,
    timestamp TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS analysis_cache (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_issues_status ON issues(status);
CREATE INDEX IF NOT EXISTS idx_issues_category ON issues(category);
CREATE INDEX IF NOT EXISTS idx_issues_created ON issues(created_at);
CREATE INDEX IF NOT EXISTS idx_issues_fingerprint ON issues(fingerprint);
CREATE INDEX IF NOT EXISTS idx_history_issue ON status_history(issue_id);
