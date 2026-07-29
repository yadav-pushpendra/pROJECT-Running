"""
database.py
------------
Handles all SQL (SQLite) operations for the HireEasy project:
creating tables, inserting job descriptions, candidates, analyzed
resume data, and match scores, plus querying ranked results.
"""

import sqlite3
from datetime import datetime

DB_NAME = "hireeasy.db"


def get_connection(db_name=DB_NAME):
    conn = sqlite3.connect(db_name)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database(db_name=DB_NAME):
    """Creates all required tables if they do not already exist."""
    conn = get_connection(db_name)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions (
            jd_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            required_skills TEXT,
            min_experience INTEGER,
            raw_text TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            candidate_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            resume_file TEXT NOT NULL,
            raw_text TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS resume_analysis (
            analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            extracted_skills TEXT,
            education TEXT,
            experience_years REAL,
            FOREIGN KEY (candidate_id) REFERENCES candidates (candidate_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            score_id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            jd_id INTEGER NOT NULL,
            similarity_score REAL,
            skill_match_score REAL,
            final_score REAL,
            rank INTEGER,
            FOREIGN KEY (candidate_id) REFERENCES candidates (candidate_id),
            FOREIGN KEY (jd_id) REFERENCES job_descriptions (jd_id)
        )
    """)

    conn.commit()
    conn.close()


def insert_job_description(title, required_skills, min_experience, raw_text, db_name=DB_NAME):
    conn = get_connection(db_name)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO job_descriptions (title, required_skills, min_experience, raw_text, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (title, ",".join(required_skills), min_experience, raw_text, datetime.now().isoformat()))
    conn.commit()
    jd_id = cur.lastrowid
    conn.close()
    return jd_id


def insert_candidate(name, email, phone, resume_file, raw_text, db_name=DB_NAME):
    conn = get_connection(db_name)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO candidates (name, email, phone, resume_file, raw_text, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (name, email, phone, resume_file, raw_text, datetime.now().isoformat()))
    conn.commit()
    candidate_id = cur.lastrowid
    conn.close()
    return candidate_id


def insert_resume_analysis(candidate_id, extracted_skills, education, experience_years, db_name=DB_NAME):
    conn = get_connection(db_name)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO resume_analysis (candidate_id, extracted_skills, education, experience_years)
        VALUES (?, ?, ?, ?)
    """, (candidate_id, ",".join(extracted_skills), education, experience_years))
    conn.commit()
    conn.close()


def insert_score(candidate_id, jd_id, similarity_score, skill_match_score, final_score, db_name=DB_NAME):
    conn = get_connection(db_name)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO scores (candidate_id, jd_id, similarity_score, skill_match_score, final_score)
        VALUES (?, ?, ?, ?, ?)
    """, (candidate_id, jd_id, similarity_score, skill_match_score, final_score))
    conn.commit()
    conn.close()


def update_ranks(jd_id, db_name=DB_NAME):
    """Assigns rank 1..N to candidates for a given job description based on final_score."""
    conn = get_connection(db_name)
    cur = conn.cursor()
    cur.execute("""
        SELECT score_id FROM scores WHERE jd_id = ? ORDER BY final_score DESC
    """, (jd_id,))
    rows = cur.fetchall()
    for i, (score_id,) in enumerate(rows, start=1):
        cur.execute("UPDATE scores SET rank = ? WHERE score_id = ?", (i, score_id))
    conn.commit()
    conn.close()


def get_ranked_candidates(jd_id, db_name=DB_NAME):
    """Returns ranked candidates with their scores and analysis for a given JD."""
    conn = get_connection(db_name)
    cur = conn.cursor()
    cur.execute("""
        SELECT s.rank, c.name, c.email, s.similarity_score, s.skill_match_score,
               s.final_score, r.extracted_skills, r.experience_years
        FROM scores s
        JOIN candidates c ON s.candidate_id = c.candidate_id
        LEFT JOIN resume_analysis r ON r.candidate_id = c.candidate_id
        WHERE s.jd_id = ?
        ORDER BY s.rank ASC
    """, (jd_id,))
    rows = cur.fetchall()
    conn.close()
    return rows


if __name__ == "__main__":
    initialize_database()
    print("Database initialized:", DB_NAME)
