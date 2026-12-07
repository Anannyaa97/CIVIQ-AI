import streamlit as st

import config
from components.branding import page_header
from services import ai_service, embedding_service

page_header("About CIVIQ AI", "Smarter Cities. Stronger Communities.")
st.markdown("""
### What it is
CIVIQ AI is a civic intelligence platform. CIV stands for Civic, IQ for Intelligence. It turns
community-reported problems into structured, prioritised, trackable information.

### Why civic intelligence matters
Scattered complaints hide patterns. Seen together, they can show where a problem keeps returning
and what may deserve attention first.

### How it works
1. A citizen submits a report.
2. It is classified and summarised (Gemini, or labelled rules).
3. Similar reports are suggested.
4. A priority is recommended, with reasons.
5. It appears on the map and in the insights.
6. An administrator reviews and updates it.
7. The citizen tracks it by ID.

### The role of AI and of people
AI suggests category, summary, priority and next steps. It does not verify incidents or take
action. Administrators can correct every classification and make the final decision.

### Privacy and responsible AI
- Report text, location and photos are visible publicly. Do not include personal details.
- Contact details are optional and shown only in the Admin Console.
- Text goes to Gemini only with consent; contact and photos are never sent.
- Emails and phone numbers are redacted on a best-effort basis, which can miss things.
- AI output can be inaccurate and requires human review.

### Prototype notice
This is a hackathon prototype. It is **not connected to any live government complaint system**,
and the administrator login is a demonstration only. Use fictional data.
""")
st.subheader("Current system status")
st.write(f"Gemini analysis: {'configured, model ' + config.gemini_model() if ai_service.is_configured() else 'not configured (rule-based fallback)'}")
method = embedding_service.method()
st.write(f"Duplicate detection: {'keyword fallback' if method == 'keyword' else method}")
