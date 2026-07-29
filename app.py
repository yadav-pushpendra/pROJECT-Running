"""
app.py
------
Streamlit web front-end for HireEasy.

This does NOT change the pipeline logic in database.py / resume_parser.py /
document_analyzer.py / matcher.py at all -- it just calls those same
functions (the same ones main.py uses) and renders the results in a
browser instead of the console, so the project can run live on
Streamlit Community Cloud.

Run locally with:  streamlit run app.py
"""

import os
import glob
import tempfile

import matplotlib
matplotlib.use("Agg")  # headless backend, required on Streamlit Cloud
import matplotlib.pyplot as plt
import streamlit as st

import database
import resume_parser
import document_analyzer
import matcher

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_data")
DB_PATH = os.path.join(tempfile.gettempdir(), "hireeasy_streamlit.db")

st.set_page_config(page_title="HireEasy", page_icon="🧑‍💼", layout="wide")
st.title("🧑‍💼 HireEasy — AI-Based Resume Screening")
st.caption(
    "Python + SQL resume screening pipeline: parses resumes, extracts "
    "skills/education/experience, scores each candidate against a job "
    "description with TF-IDF cosine similarity + skill matching, and "
    "ranks them."
)

# ---------------------------------------------------------------------
# Sidebar: choose data source
# ---------------------------------------------------------------------
st.sidebar.header("1. Job description")
use_sample_jd = st.sidebar.checkbox("Use sample job description", value=True)

if use_sample_jd:
    with open(os.path.join(SAMPLE_DIR, "job_description.txt"), "r", encoding="utf-8") as f:
        jd_text = f.read()
else:
    jd_text = st.sidebar.text_area(
        "Paste job description text",
        height=200,
        placeholder=(
            "Title: Data Analyst\n"
            "Required Skills: python, sql, machine learning\n"
            "Minimum Experience: 2 years\n"
        ),
    )

st.sidebar.header("2. Resumes")
use_sample_resumes = st.sidebar.checkbox("Use sample resumes", value=True)

uploaded_files = None
if not use_sample_resumes:
    uploaded_files = st.sidebar.file_uploader(
        "Upload resumes (.pdf, .docx, .txt)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
    )

run_clicked = st.sidebar.button("Run screening", type="primary")


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def parse_jd(jd_text):
    required_skills, min_experience = [], 0
    for line in jd_text.split("\n"):
        if line.lower().startswith("required skills:"):
            required_skills = [s.strip() for s in line.split(":", 1)[1].split(",") if s.strip()]
        if line.lower().startswith("minimum experience:"):
            digits = "".join(ch for ch in line if ch.isdigit())
            min_experience = int(digits) if digits else 0
    return required_skills, min_experience


def get_resume_filepaths(tmpdir):
    """Returns a list of resume file paths, from sample_data or uploads."""
    if use_sample_resumes:
        return sorted(glob.glob(os.path.join(SAMPLE_DIR, "resume_*.txt")))

    paths = []
    for uf in uploaded_files or []:
        dest = os.path.join(tmpdir, uf.name)
        with open(dest, "wb") as out:
            out.write(uf.getbuffer())
        paths.append(dest)
    return paths


def run_pipeline(jd_text, resume_paths):
    """Mirrors main.py's run_pipeline(), but writes to DB_PATH (a temp
    file that's safe to write to on Streamlit Cloud) instead of the
    default relative hireeasy.db."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    database.initialize_database(db_name=DB_PATH)

    required_skills, min_experience = parse_jd(jd_text)
    jd_id = database.insert_job_description(
        title="Job Description",
        required_skills=required_skills,
        min_experience=min_experience,
        raw_text=jd_text,
        db_name=DB_PATH,
    )

    for filepath in resume_paths:
        parsed = resume_parser.parse_resume(filepath)
        analysis = document_analyzer.analyze_document(parsed["raw_text"])

        candidate_id = database.insert_candidate(
            name=parsed["name"],
            email=parsed["email"],
            phone=parsed["phone"],
            resume_file=parsed["file"],
            raw_text=parsed["raw_text"],
            db_name=DB_PATH,
        )
        database.insert_resume_analysis(
            candidate_id=candidate_id,
            extracted_skills=analysis["skills"],
            education=analysis["education"],
            experience_years=analysis["experience_years"],
            db_name=DB_PATH,
        )
        similarity_score, skill_match_score, final_score = matcher.score_candidate(
            resume_text=parsed["raw_text"],
            candidate_skills=analysis["skills"],
            jd_text=jd_text,
            required_skills=required_skills,
        )
        database.insert_score(
            candidate_id, jd_id, similarity_score, skill_match_score, final_score,
            db_name=DB_PATH,
        )

    database.update_ranks(jd_id, db_name=DB_PATH)
    return jd_id


# ---------------------------------------------------------------------
# Main panel
# ---------------------------------------------------------------------
if run_clicked:
    if not jd_text.strip():
        st.error("Please provide a job description first.")
        st.stop()

    with tempfile.TemporaryDirectory() as tmpdir:
        resume_paths = get_resume_filepaths(tmpdir)
        if not resume_paths:
            st.error("Please upload at least one resume, or tick 'Use sample resumes'.")
            st.stop()

        with st.spinner(f"Screening {len(resume_paths)} resume(s)..."):
            jd_id = run_pipeline(jd_text, resume_paths)
            rows = database.get_ranked_candidates(jd_id, db_name=DB_PATH)

    if not rows:
        st.warning("No candidates were scored. Check that resumes contain readable text.")
        st.stop()

    st.success(f"Screened {len(rows)} candidate(s).")

    # ---- Ranked table ----
    st.subheader("Ranked shortlist")
    table_data = [
        {
            "Rank": r[0], "Candidate": r[1], "Email": r[2],
            "Similarity": r[3], "Skill Match": r[4],
            "Final Score": r[5], "Skills": r[6], "Experience (yrs)": r[7],
        }
        for r in rows
    ]
    st.dataframe(table_data, use_container_width=True, hide_index=True)

    # ---- Bar chart ----
    st.subheader("Candidate ranking")
    names = [r[1] for r in rows]
    scores = [r[5] for r in rows]
    colors = ["#2E7D32" if s == max(scores) else "#66BB6A" for s in scores]

    fig1, ax1 = plt.subplots(figsize=(8, 5))
    bars = ax1.bar(names, scores, color=colors)
    ax1.set_title("HireEasy - Candidate Ranking by Final Match Score")
    ax1.set_xlabel("Candidate")
    ax1.set_ylabel("Final Score (0-1)")
    ax1.set_ylim(0, 1)
    for bar, score in zip(bars, scores):
        ax1.text(bar.get_x() + bar.get_width() / 2, score + 0.02, f"{score:.2f}", ha="center")
    st.pyplot(fig1)

    # ---- Scatter plot ----
    st.subheader("Similarity vs. skill match")
    sims = [r[3] for r in rows]
    skills = [r[4] for r in rows]
    fig2, ax2 = plt.subplots(figsize=(7, 5))
    ax2.scatter(sims, skills, s=[300 * s + 50 for s in scores], c=scores, cmap="Greens")
    for r in rows:
        ax2.annotate(r[1], (r[3], r[4]), textcoords="offset points", xytext=(6, 6))
    ax2.set_xlabel("Similarity score")
    ax2.set_ylabel("Skill match score")
    ax2.set_title("Similarity vs. Skill Match (size/colour = final score)")
    st.pyplot(fig2)

else:
    st.info("Set your options in the sidebar, then click **Run screening**.")
