import hashlib

import streamlit as st

import config
from components.branding import get_db, page_header, safe, source_label
from database.db import DuplicateSubmission
from services import ai_service
from services.report_service import ValidationError, submit_report
from services.validation import parse_coordinates, process_image

SAMPLE_PLACES = {
    "Enter my own": ("", "", ""),
    "Sample: Market Road, Maple Ward": ("Market Road, Maple Ward", "21.14620", "79.08850"),
    "Sample: Station Lane, River Ward": ("Station Lane, River Ward", "21.15310", "79.09640"),
    "Sample: School Street, Hill Ward": ("School Street, Hill Ward", "21.13950", "79.08010"),
}
AUTO = "Let the analysis suggest"

db = get_db()
page_header("Report an Issue", "Describe a local civic problem. You will get an ID to track it.")
st.warning("In immediate danger, contact your local emergency services. This prototype does "
           "not alert anyone.", icon=":material/emergency:")


def fill_sample():
    loc, lat, lon = SAMPLE_PLACES[st.session_state.sample_place]
    st.session_state.update(r_location=loc, r_lat=lat, r_lon=lon)


done = st.session_state.get("last_report")
if done:
    st.success(f"Report saved. Your issue ID is **{done['id']}**. Keep it to track progress.")
    st.code(done["id"], language=None)
    source_label(done["analysis"])
    a = done["analysis"]
    st.markdown(f"**Category:** {done['category']} (suggested: {a['category']})  \n"
                f"**Summary:** {safe(a['summary'])}  \n"
                f"**Priority:** {safe(done['assessment']['reason'])}  \n"
                f"**Recommended next action:** {safe(a['next_action'])}")
    if done["matches"]:
        st.subheader("Similar reports found")
        for m in done["matches"]:
            dist = f" · {m['distance_m']:.0f} m away" if m["distance_m"] is not None else ""
            kind = "keyword fallback" if m["method"] == "keyword" else "semantic embedding"
            st.markdown(f"- **{m['id']}** {safe(m['title'])} · score {m['score']:.0%} ({kind})"
                        f"{dist} · {m['category']} · {safe(m['location'])} · {m['status']}")
        st.caption("Similarity does not prove these are the same incident. Your report stays "
                   "separate unless an administrator confirms a match.")
    else:
        st.caption("No similar reports were found.")
    if st.button("Report another issue", type="primary"):
        del st.session_state.last_report
        for key in ("r_title", "r_desc", "r_location", "r_lat", "r_lon", "r_contact",
                    "r_consent", "sample_place", "r_category"):
            st.session_state.pop(key, None)
        st.session_state.upload_round = st.session_state.get("upload_round", 0) + 1
        st.rerun()
    st.stop()

st.selectbox("Demo location helper (fictional localities)", list(SAMPLE_PLACES),
             key="sample_place", on_change=fill_sample)
title = st.text_input("Issue title *", key="r_title", max_chars=config.MAX_TITLE)
description = st.text_area("Detailed description *", key="r_desc", height=140,
                           max_chars=config.MAX_DESCRIPTION,
                           help="Do not include names, phone numbers or other personal details.")
category = st.selectbox("Category", [AUTO] + config.CATEGORIES, key="r_category")
location = st.text_input("Location or locality *", key="r_location", max_chars=160)
c1, c2 = st.columns(2)
lat = c1.text_input("Latitude (optional)", key="r_lat")
lon = c2.text_input("Longitude (optional)", key="r_lon")
photo = st.file_uploader(f"Photo (optional, JPEG/PNG/WEBP, up to {config.MAX_IMAGE_MB} MB)",
                         type=["jpg", "jpeg", "png", "webp"],
                         key=f"photo{st.session_state.get('upload_round', 0)}")
image = None
if photo:
    try:
        image = process_image(photo.getvalue())
        st.image(image, width=320, caption="Preview. Photos are visible publicly: avoid faces "
                                           "and number plates.")
    except ValueError as exc:
        st.error(str(exc))
contact = st.text_input("Contact (optional, shown only in the Admin Console)", key="r_contact",
                        max_chars=120)
consent = False
if ai_service.is_configured():
    consent = st.checkbox(
        "Send the title, description and location text to Google Gemini for AI analysis. "
        "Photo and contact are never sent.", key="r_consent")
    st.caption("Without consent, a rule-based analysis is used.")
else:
    st.caption("Gemini is not configured, so this report will get a labelled rule-based analysis.")

if st.button("Submit report", type="primary", disabled=bool(photo and image is None)):
    try:
        latitude, longitude = parse_coordinates(lat, lon)
        with st.spinner("Analysing, checking for similar reports and saving..."):
            result = submit_report(
                db, title=title, description=description, location=location,
                category=None if category == AUTO else category, latitude=latitude,
                longitude=longitude, contact=contact,
                image=photo.getvalue() if photo else None, consent=consent)
        st.session_state.last_report = result
        st.rerun()
    except ValidationError as exc:
        for error in exc.errors:
            st.error(error)
    except DuplicateSubmission as exc:
        st.warning(f"This exact report was just submitted as {exc.issue_id}.")
    except ValueError as exc:
        st.error(str(exc))
