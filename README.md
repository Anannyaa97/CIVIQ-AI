# CIVIQ AI

**Smarter Cities. Stronger Communities.** A civic intelligence platform (hackathon prototype).
It is not connected to any government system. All demo data is fictional.

## Run locally
Python 3.11+ is recommended.

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env               # optional: add GEMINI_API_KEY, change ADMIN_PASSWORD
    streamlit run app.py

No API key is needed. Without one, analysis is rule-based and labelled as such.
If `.env` is not created, the demo admin password is `civiq-demo`. If you copy the example,
it is whatever you set in `ADMIN_PASSWORD`.

- **Gemini:** the model name comes from `GEMINI_MODEL` (default `gemini-3.8-flash`).
- **Embeddings:** `all-MiniLM-L6-v2` downloads on first use. If it cannot load, keyword matching
  is used and labelled. The About page shows which is active.
- **Maps:** need internet access in the browser (OpenStreetMap tiles and CDN scripts).

## Tests

    pytest -q

Tests run offline: Gemini and the embedding model are stubbed.

## Demo script (about 4 minutes)
1. Overview: **Load Demo Data**.
2. Report an Issue: choose "Sample: Market Road", report a pothole.
3. Report a second, similarly worded pothole there. Show the matches, analysis and priority.
4. Explore Issues: filter to Road Damage and show the map.
5. Civic Intelligence: show the recurring pattern in Maple Ward.
6. Admin Console: sign in, confirm a match, set status to Under Review.
7. Explore Issues, Track by ID: paste the ID.

## Structure
`app.py` (navigation), `pages/` (UI), `components/` (shared UI), `services/` (AI, embeddings,
duplicates, priority, insights, validation, submission), `database/` (all SQL, schema, demo data).

## How decisions are made
- **Priority:** keyword severity and safety signals, essential service, sensitive location,
  recurrence and related report count. Critical requires a described serious hazard (or an AI
  suggestion of Critical). Administrators can override with a recorded reason.
- **Duplicates:** 65% text similarity, 15% category, 20% proximity; reports over 1 km apart are
  not matched. Thresholds are configurable and were tuned only on the sample data (keyword mode).
  Calibrate `SIMILARITY_THRESHOLD` for the embedding model before relying on it.

## Privacy and limitations
- Titles, descriptions, locations and photos are public. Contact details are admin only.
- Redaction of emails and phone numbers is best effort and does not remove names.
- Photo metadata (including GPS) is stripped.
- Demo authentication only: one shared password, no rate limiting, no user accounts.
- Anyone can submit or load/reset sample data; there is no abuse protection.
- Anyone with an issue ID can track it.

## Put it on GitHub

    git init
    git add .
    git status        # confirm no .env, secrets.toml or database files are listed
    git commit -m "CIVIQ AI MVP"
    git branch -M main
    git remote add origin https://github.com/<you>/CIVIQ-AI.git
    git push -u origin main

## Deploy to Streamlit Community Cloud
1. Sign in at share.streamlit.io with GitHub and create an app from your repository.
2. Main file: `app.py`. Under advanced settings choose Python 3.11.
3. Paste the contents of `.streamlit/secrets.toml.example` into **Secrets** with real values.
   Always set `ADMIN_PASSWORD`.
4. If the app runs out of memory, remove `sentence-transformers` and the `--extra-index-url`
   line from `requirements.txt`; keyword matching takes over.

## Persistence
Hosted Streamlit storage is temporary: the SQLite file can be lost on restart or redeploy.
For persistent public data, migrate to Supabase/PostgreSQL:
1. Recreate `database/schema.sql` in PostgreSQL (`BYTEA` for images, or Supabase Storage;
   identity columns instead of `AUTOINCREMENT`).
2. Implement the `Database` methods with `psycopg` (`%s` placeholders; replace
   `INSERT OR REPLACE/IGNORE`, `PRAGMA` and `BEGIN IMMEDIATE`).
3. Keep the connection string in secrets, enable row-level security, and add real authentication.
