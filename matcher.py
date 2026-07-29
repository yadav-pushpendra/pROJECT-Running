"""
matcher.py
----------
Scores each candidate against a job description using two signals:

1. Semantic similarity - TF-IDF vectorization of the full resume text and
   the job description text, compared with cosine similarity. This
   captures overall contextual closeness, not just keyword overlap.

2. Skill match score - the fraction of the job's required skills that
   were actually found in the candidate's resume by the document analyzer.

The two are combined into a single weighted final_score used for ranking.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


SIMILARITY_WEIGHT = 0.5
SKILL_WEIGHT = 0.5


def compute_similarity_score(resume_text, jd_text):
    """Returns a 0-1 cosine similarity score between resume and JD text."""
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
    score = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
    return round(float(score), 4)


def compute_skill_match_score(candidate_skills, required_skills):
    """Returns the fraction of required skills present in the candidate's skills."""
    if not required_skills:
        return 0.0
    candidate_set = set(s.lower() for s in candidate_skills)
    required_set = set(s.lower() for s in required_skills)
    matched = candidate_set.intersection(required_set)
    return round(len(matched) / len(required_set), 4)


def compute_final_score(similarity_score, skill_match_score):
    return round(
        SIMILARITY_WEIGHT * similarity_score + SKILL_WEIGHT * skill_match_score, 4
    )


def score_candidate(resume_text, candidate_skills, jd_text, required_skills):
    similarity_score = compute_similarity_score(resume_text, jd_text)
    skill_match_score = compute_skill_match_score(candidate_skills, required_skills)
    final_score = compute_final_score(similarity_score, skill_match_score)
    return similarity_score, skill_match_score, final_score
