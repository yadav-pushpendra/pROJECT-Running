"""
main.py
-------
HireEasy - AI-Based Resume Screening System for HR
Orchestrates the full pipeline:

  1. Read the job description.
  2. Read every resume in the sample_data folder.
  3. Parse each resume (resume_parser.py) -> raw text + contact info.
  4. Analyze each resume (document_analyzer.py) -> skills, education, experience.
  5. Score each candidate against the JD (matcher.py) -> similarity + skill match.
  6. Store everything in the SQLite database (database.py).
  7. Print (and rank) the shortlist, and save a bar chart of the results.

Run with:  python3 main.py
"""

import os
import glob
import matplotlib.pyplot as plt

import database
import resume_parser
import document_analyzer
import matcher

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def load_job_description():
    jd_path = os.path.join(SAMPLE_DIR, "job_description.txt")
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    # naive extraction of the "Required Skills:" line for demo purposes
    required_skills = []
    min_experience = 0
    for line in jd_text.split("\n"):
        if line.lower().startswith("required skills:"):
            required_skills = [s.strip() for s in line.split(":", 1)[1].split(",")]
        if line.lower().startswith("minimum experience:"):
            digits = "".join(ch for ch in line if ch.isdigit())
            min_experience = int(digits) if digits else 0

    return jd_text, required_skills, min_experience


def run_pipeline():
    database.initialize_database()

    jd_text, required_skills, min_experience = load_job_description()
    jd_id = database.insert_job_description(
        title="Data Analyst (Python & SQL)",
        required_skills=required_skills,
        min_experience=min_experience,
        raw_text=jd_text,
    )

    resume_files = sorted(glob.glob(os.path.join(SAMPLE_DIR, "resume_*.txt")))
    print(f"Found {len(resume_files)} resumes to process.\n")

    for filepath in resume_files:
        parsed = resume_parser.parse_resume(filepath)
        analysis = document_analyzer.analyze_document(parsed["raw_text"])

        candidate_id = database.insert_candidate(
            name=parsed["name"],
            email=parsed["email"],
            phone=parsed["phone"],
            resume_file=parsed["file"],
            raw_text=parsed["raw_text"],
        )

        database.insert_resume_analysis(
            candidate_id=candidate_id,
            extracted_skills=analysis["skills"],
            education=analysis["education"],
            experience_years=analysis["experience_years"],
        )

        similarity_score, skill_match_score, final_score = matcher.score_candidate(
            resume_text=parsed["raw_text"],
            candidate_skills=analysis["skills"],
            jd_text=jd_text,
            required_skills=required_skills,
        )

        database.insert_score(candidate_id, jd_id, similarity_score, skill_match_score, final_score)

        print(f"Processed: {parsed['name']:<15} | skills={analysis['skills']}")

    database.update_ranks(jd_id)
    return jd_id


def print_shortlist(jd_id):
    rows = database.get_ranked_candidates(jd_id)
    print("\n" + "=" * 90)
    print(f"{'Rank':<5}{'Candidate':<15}{'Similarity':<12}{'Skill Match':<13}{'Final Score':<13}{'Experience':<12}")
    print("=" * 90)
    for rank, name, email, sim, skill, final, skills, exp in rows:
        print(f"{rank:<5}{name:<15}{sim:<12}{skill:<13}{final:<13}{exp:<12}")
    print("=" * 90)
    return rows


def plot_results(rows, out_path):
    names = [r[1] for r in rows]
    scores = [r[5] for r in rows]
    colors = ["#2E7D32" if s == max(scores) else "#66BB6A" for s in scores]

    plt.figure(figsize=(8, 5))
    bars = plt.bar(names, scores, color=colors)
    plt.title("HireEasy - Candidate Ranking by Final Match Score")
    plt.xlabel("Candidate")
    plt.ylabel("Final Score (0-1)")
    plt.ylim(0, 1)
    for bar, score in zip(bars, scores):
        plt.text(bar.get_x() + bar.get_width() / 2, score + 0.02, f"{score:.2f}", ha="center")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"\nChart saved to: {out_path}")


if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    jd_id = run_pipeline()
    rows = print_shortlist(jd_id)
    plot_results(rows, os.path.join(OUTPUT_DIR, "candidate_ranking.png"))
