"""
document_analyzer.py
---------------------
The "Document Analyzer" component of HireEasy.
Given raw resume text, it extracts:
  - technical/soft skills (keyword matching against a skill dictionary)
  - highest education qualification
  - estimated years of experience

This is intentionally rule-based (regex + keyword lookup) rather than a
deep NLP model, so it stays fast, transparent, and easy to extend with
new skills/degrees without retraining anything.
"""

import re

SKILL_DICTIONARY = [
    "python", "java", "c++", "c", "sql", "mysql", "postgresql", "sqlite",
    "javascript", "react", "node.js", "django", "flask", "machine learning",
    "deep learning", "nlp", "natural language processing", "data analysis",
    "data visualization", "pandas", "numpy", "scikit-learn", "tensorflow",
    "keras", "pytorch", "html", "css", "git", "aws", "azure", "docker",
    "kubernetes", "excel", "power bi", "tableau", "communication",
    "teamwork", "leadership", "problem solving", "project management",
    "rest api", "linux", "spring boot", "r programming", "hadoop", "spark",
]

EDUCATION_LEVELS = [
    ("phd", 5), ("doctorate", 5),
    ("m.tech", 4), ("mtech", 4), ("mca", 4), ("mba", 4), ("m.sc", 4), ("msc", 4), ("master", 4),
    ("b.tech", 3), ("btech", 3), ("bca", 3), ("b.sc", 3), ("bsc", 3), ("bachelor", 3),
    ("diploma", 2),
    ("high school", 1), ("12th", 1), ("hsc", 1),
]

EXPERIENCE_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs|year)\s+(?:of\s+)?experience", re.IGNORECASE
)


def extract_skills(text):
    text_lower = text.lower()
    found = []
    for skill in SKILL_DICTIONARY:
        # Word-boundary match so short skills like "c" or "r" don't match
        # inside unrelated words (e.g. "c" inside "experience").
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found.append(skill)
    return sorted(set(found))


def extract_education(text):
    text_lower = text.lower()
    best_level = "Not specified"
    best_rank = 0
    for keyword, rank in EDUCATION_LEVELS:
        if keyword in text_lower and rank > best_rank:
            best_rank = rank
            best_level = keyword.upper()
    return best_level


def extract_experience_years(text):
    matches = EXPERIENCE_PATTERN.findall(text)
    if matches:
        return max(float(m) for m in matches)
    return 0.0


def analyze_document(text):
    """Runs the full document analysis pipeline on one resume's text."""
    return {
        "skills": extract_skills(text),
        "education": extract_education(text),
        "experience_years": extract_experience_years(text),
    }


if __name__ == "__main__":
    sample = """
    Jane Doe
    jane.doe@email.com | +91 9876543210
    B.Tech in Computer Science, 2021
    3 years of experience in Python, SQL, Machine Learning and Data Analysis.
    Worked with Pandas, Scikit-learn and Power BI for reporting.
    """
    print(analyze_document(sample))
