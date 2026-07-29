# HireEasy — AI-Based Resume Screening System for HR (Python + SQL)

A working, end-to-end resume screening and ranking pipeline built with
Python and SQL (SQLite). Given a job description and a folder of resumes
(PDF, DOCX, or TXT), it parses each resume, analyzes it for skills/
education/experience, scores it against the job description, stores
everything in a SQL database, and prints a ranked, explainable shortlist.

## Project structure

```
hireeasy/
├── database.py            # SQLite schema + CRUD (job_descriptions, candidates,
│                           #   resume_analysis, scores tables)
├── resume_parser.py        # Extracts raw text + contact info from PDF/DOCX/TXT
├── document_analyzer.py    # Extracts skills, education level, experience (yrs)
├── matcher.py               # TF-IDF cosine similarity + skill-match scoring
├── main.py                  # Orchestrates the full pipeline end-to-end
├── sample_data/
│   ├── job_description.txt
│   └── resume_*.txt         # 4 sample resumes with varying fit
└── output/                  # Generated charts land here when you run main.py
```

## Setup

```bash
pip install scikit-learn pdfplumber python-docx matplotlib
```

## Run the demo

```bash
python3 main.py
```

This will:
1. Initialize `hireeasy.db` (SQLite) with the required tables.
2. Read the sample job description and all `resume_*` files in `sample_data/`.
3. Parse, analyze, and score every resume.
4. Print a ranked shortlist to the console.
5. Save two charts to `output/`: a ranking bar chart and a
   similarity-vs-skill-match scatter plot.

## Using your own resumes / job description

- Drop your own `.pdf`, `.docx`, or `.txt` resumes into `sample_data/`
  (or point `main.py` at a different folder).
- Edit `sample_data/job_description.txt`, keeping the `Required Skills:`
  and `Minimum Experience:` lines in the same format so `main.py` can
  parse them.
- To add new skills or education levels the analyzer should recognize,
  edit the `SKILL_DICTIONARY` and `EDUCATION_LEVELS` lists at the top of
  `document_analyzer.py`.

## Querying the database directly

Every result is stored in `hireeasy.db`, so you can query it directly,
e.g. with Python's `sqlite3` module or any SQLite browser:

```sql
SELECT c.name, s.final_score, r.extracted_skills
FROM scores s
JOIN candidates c ON s.candidate_id = c.candidate_id
LEFT JOIN resume_analysis r ON r.candidate_id = c.candidate_id
ORDER BY s.final_score DESC;
```

## Notes

- This is a rule-based / classical-ML pipeline (TF-IDF + keyword
  dictionaries), not a deep-learning model — it's intentionally
  transparent: every score can be traced back to specific matched
  skills and similarity values in the database.
- See the accompanying project report (HireEasy_Project_Report.docx)
  for the full write-up, literature review, methodology, and
  discussion of limitations (e.g. bias auditing is not yet built in).
