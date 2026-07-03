"""
AI Hiring Intelligence Engine — Streamlit demo UI.

Run standalone with: streamlit run frontend/app.py
(No separate backend process needed — it imports the engine directly.)
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd

from backend.job_intent import analyze_job
from backend.candidate_intel import analyze_candidate
from backend.matching import rank_candidates
from backend.explain import explain_shortlist
from backend.resume_parser import parse_resume_files

st.set_page_config(page_title="AI Hiring Intelligence Engine", layout="wide")

st.title("🎯 AI Hiring Intelligence Engine")
st.caption("Company Intent → Candidate Intent → Hiring Success")

DEFAULT_JD = """Senior AI Engineer

Required skills:
Python
LLMs
RAG
AWS

Nice to have:
Docker
Kubernetes

Build scalable AI products.
Deploy enterprise search systems.
"""

with st.sidebar:
    st.header("⚙️ How it works")
    st.markdown(
        "1. **Job Intent Engine** decodes what the company *actually* wants "
        "(assumes the JD is noisy)\n"
        "2. **Candidate Intelligence Engine** verifies what each candidate "
        "*actually* offers, with evidence\n"
        "3. **Matching + Ranking Engine** scores multiple fit signals, not "
        "just keyword overlap\n"
        "4. **Explainability Layer** shows *why* each candidate ranked where they did"
    )

st.subheader("1️⃣ Job Description")
jd_text = st.text_area("Paste the job description", value=DEFAULT_JD, height=220)

st.subheader("2️⃣ Candidates — Bulk Resume Upload")
st.caption("Drop in multiple resumes at once (PDF, DOCX, or TXT). Text is extracted automatically.")

uploaded_files = st.file_uploader(
    "Upload resumes",
    type=["pdf", "docx", "txt"],
    accept_multiple_files=True,
    help="You can select or drag-and-drop multiple files at once.",
)

# Cache parse results in session_state, keyed by a signature of the
# uploaded batch, so re-running the app (e.g. toggling a checkbox
# below) doesn't re-parse files that haven't changed.
candidates_input = []

if uploaded_files:
    batch_signature = tuple((f.name, f.size) for f in uploaded_files)
    if st.session_state.get("_parsed_batch_sig") != batch_signature:
        with st.spinner(f"Extracting text from {len(uploaded_files)} resume(s)..."):
            files_bytes = [(f.name, f.getvalue()) for f in uploaded_files]
            parsed = parse_resume_files(files_bytes)
        st.session_state["_parsed_batch_sig"] = batch_signature
        st.session_state["_parsed_results"] = parsed

    parsed_results = st.session_state.get("_parsed_results", [])
    successes = [p for p in parsed_results if p["success"]]
    failures = [p for p in parsed_results if not p["success"]]

    status_cols = st.columns(2)
    status_cols[0].metric("✅ Parsed successfully", len(successes))
    status_cols[1].metric("⚠️ Failed to parse", len(failures))

    if failures:
        with st.expander(f"⚠️ {len(failures)} file(s) couldn't be parsed", expanded=False):
            for f in failures:
                st.write(f"- **{f['filename']}**: {f['error']}")

    if successes:
        st.markdown("**Review & edit extracted candidates:**")
        for i, p in enumerate(successes):
            with st.expander(f"📄 {p['filename']} → {p['name']}", expanded=False):
                c1, c2 = st.columns([1, 2])
                with c1:
                    name = st.text_input("Name", value=p["name"], key=f"bulk_name_{i}")
                    titles = st.text_input(
                        "Past titles (oldest → newest, comma-separated)",
                        value="", key=f"bulk_titles_{i}",
                    )
                    updated = st.number_input(
                        "Profile updated (days ago)", min_value=0, max_value=2000,
                        value=30, key=f"bulk_updated_{i}",
                    )
                    applied = st.checkbox("Applied recently", value=True, key=f"bulk_applied_{i}")
                    recruiter = st.checkbox("Recent recruiter activity", value=False, key=f"bulk_recruiter_{i}")
                with c2:
                    resume = st.text_area(
                        "Extracted resume text (editable)",
                        value=p["resume_text"], height=150, key=f"bulk_resume_{i}",
                    )
            candidates_input.append({
                "name": name or p["name"],
                "resume_text": resume,
                "titles": [t.strip() for t in titles.split(",") if t.strip()],
                "signals": {
                    "profile_updated_days_ago": updated,
                    "applied_recently": applied,
                    "recruiter_activity": recruiter,
                },
            })
else:
    st.info("👆 Upload one or more resumes (PDF, DOCX, or TXT) to get started.")

run = st.button("🚀 Run Hiring Intelligence Engine", type="primary", use_container_width=True)

if run:
    if not jd_text.strip():
        st.error("Please provide a job description.")
        st.stop()

    with st.spinner("Analyzing job intent, verifying candidates, and ranking..."):
        job_intel = analyze_job(jd_text)
        candidates_intel = [
            analyze_candidate(c["name"], c["resume_text"], c["titles"], c["signals"])
            for c in candidates_input if c["resume_text"].strip()
        ]
        if not candidates_intel:
            st.error("Please provide at least one candidate resume.")
            st.stop()
        ranked = rank_candidates(job_intel, candidates_intel, jd_text)
        explained = explain_shortlist(ranked)

    st.divider()
    st.header("💎 Job Reality Detector")
    st.caption("What the company is *actually* hiring for, decoded from a noisy JD")

    intent_df = pd.DataFrame(
        [{"Intent": k, "Weight (%)": round(v * 100, 1)} for k, v in job_intel["hidden_hiring_intent"].items()]
    ).sort_values("Weight (%)", ascending=False)
    c1, c2 = st.columns([2, 1])
    with c1:
        st.bar_chart(intent_df.set_index("Intent"))
    with c2:
        role_df = pd.DataFrame(
            [{"Role Archetype": k, "Probability": round(v * 100, 1)} for k, v in job_intel["role_archetype"].items()]
        ).sort_values("Probability", ascending=False)
        st.dataframe(role_df, hide_index=True, use_container_width=True)

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("Must-have skills", ", ".join(job_intel["must_have_skills"]) or "—")
    mc2.metric("Nice-to-have skills", ", ".join(job_intel["nice_to_have_skills"]) or "—")
    mc3.metric("Business goals detected", len(job_intel["business_goals"]))
    if job_intel["business_goals"]:
        with st.expander("Detected business goals"):
            for g in job_intel["business_goals"]:
                st.write(f"- {g}")

    st.divider()
    st.header("🏆 Explainable Shortlist")
    st.caption("Ranked not by keyword overlap, but by predicted likelihood of hiring success")

    for e in explained:
        r = next(rr for rr in ranked if rr["name"] == e["name"])
        with st.container(border=True):
            top1, top2, top3 = st.columns([1, 3, 2])
            top1.metric(f"Rank #{e['rank']}", f"{e['score']}/100")
            with top2:
                st.markdown(f"### {e['name']}")
                st.progress(min(1.0, e["score"] / 100))
            with top3:
                if r["hidden_gem_report"]:
                    st.success("💎 Hidden gem potential detected")

            sig_col, txt_col = st.columns([1, 1])
            with sig_col:
                sig_df = pd.DataFrame(
                    [{"Signal": k.replace("_", " ").title(), "Score": v} for k, v in r["signals"].items()]
                ).sort_values("Score", ascending=False)
                st.dataframe(sig_df, hide_index=True, use_container_width=True)
            with txt_col:
                st.markdown("**✅ Why they rank here**")
                for reason in e["reasons"]:
                    st.write(f"- {reason}")
                st.markdown("**⚠️ Risks**")
                for risk in e["risks"]:
                    st.write(f"- {risk}")

    st.divider()
    st.caption(
        "Traditional hiring systems match resumes to job descriptions. "
        "This system first decodes what the company actually wants, then "
        "verifies what candidates actually offer, then ranks by predicted "
        "fit across multiple explainable signals."
    )
