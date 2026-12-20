from typing import Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.utils.text_preprocessor import STOP_WORDS, preprocess_for_matching, tokenize_words


def analyze_keywords(resume_text: str, job_text: str, top_n: int = 25) -> Dict:
    """
    Extract important job-description keywords using TF-IDF weighting and compare against resume.

    Returns normalized keyword_score in [0, 1] along with matched/missing keyword metadata.
    """
    clean_jd = preprocess_for_matching(job_text)
    clean_resume = preprocess_for_matching(resume_text)

    if not clean_jd.strip():
        return {
            "keyword_score": 0.0,
            "keyword_coverage_pct": 0.0,
            "matched_keywords": [],
            "missing_keywords": [],
            "total_keywords": 0,
        }

    # Build TF-IDF on JD (and resume if available) to prioritize meaningful JD terms
    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=5000,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#.\-]{1,}\b",
        )
        matrix = vectorizer.fit_transform([clean_jd])
        feature_names = vectorizer.get_feature_names_out()
        scores = np.asarray(matrix.todense()).ravel()
    except ValueError:
        return {
            "keyword_score": 0.0,
            "keyword_coverage_pct": 0.0,
            "matched_keywords": [],
            "missing_keywords": [],
            "total_keywords": 0,
        }

    # Filter out generic stop-words and noise
    ranked_indices = np.argsort(scores)[::-1]
    selected: List[tuple[str, float]] = []
    seen = set()
    for idx in ranked_indices:
        term = str(feature_names[idx]).strip()
        weight = float(scores[idx])
        if weight <= 0 or term in seen or term in STOP_WORDS:
            continue
        if all(part in STOP_WORDS for part in term.split()):
            continue
        seen.add(term)
        selected.append((term, weight))
        if len(selected) >= top_n:
            break

    resume_lower = resume_text.lower()
    resume_tokens = set(tokenize_words(clean_resume))
    jd_lower = job_text.lower()

    matched_keywords: List[Dict] = []
    missing_keywords: List[Dict] = []
    matched_weight = 0.0
    total_weight = sum(w for _, w in selected) or 1.0

    for term, weight in selected:
        jd_freq = jd_lower.count(term)
        if " " in term:
            present = term in resume_lower or term in clean_resume
            resume_freq = resume_lower.count(term)
        else:
            present = term in resume_tokens or term in resume_lower.split()
            resume_freq = resume_lower.count(term) if present else 0

        item = {
            "keyword": term,
            "relevance": round(weight, 4),
            "jd_frequency": max(jd_freq, 1),
            "resume_frequency": resume_freq,
        }
        if present:
            matched_keywords.append(item)
            matched_weight += weight
        else:
            missing_keywords.append(item)

    keyword_score = round(matched_weight / total_weight, 4) if selected else 0.0
    coverage_pct = round((len(matched_keywords) / len(selected)) * 100, 1) if selected else 0.0

    return {
        "keyword_score": min(max(keyword_score, 0.0), 1.0),
        "keyword_coverage_pct": coverage_pct,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "total_keywords": len(selected),
    }
