import re
from typing import Dict, List, Optional

DEGREE_LEVELS = [
    (4, "Doctorate / PhD", re.compile(r"\b(ph\.?d|doctorate|d\.?phil)\b", re.IGNORECASE)),
    (3, "Master's", re.compile(r"\b(m\.?tech|m\.?s\.?\b|m\.?sc|master(?:'s|\s+of)?|mba|m\.?e\.?\b|mca)\b", re.IGNORECASE)),
    (2, "Bachelor's", re.compile(r"\b(b\.?tech|b\.?e\.?\b|b\.?s\.?\b|b\.?sc|bachelor(?:'s|\s+of)?|bca|bba)\b", re.IGNORECASE)),
    (1, "Associate / Diploma", re.compile(r"\b(associate(?:'s)?\s+degree|diploma)\b", re.IGNORECASE)),
]

FIELDS = [
    "computer science",
    "software engineering",
    "information technology",
    "data science",
    "artificial intelligence",
    "machine learning",
    "electrical engineering",
    "electronics",
    "computer engineering",
    "mathematics",
    "statistics",
    "physics",
    "business administration",
    "finance",
    "economics",
    "cybersecurity",
]


def _detect_degree(text: str) -> Optional[Dict]:
    best = None
    for level, label, pat in DEGREE_LEVELS:
        m = pat.search(text)
        if m:
            best = {"level": level, "label": label, "matched_term": m.group(0)}
            break
    return best


def _detect_fields(text: str) -> List[str]:
    lower = text.lower()
    return [f for f in FIELDS if f in lower]


def _detect_year(text: str) -> Optional[int]:
    years = [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", text)]
    return max(years) if years else None


def analyze_education(
    education_entries: List[Dict],
    resume_text: str,
    explicit_requirement: str,
    job_text: str,
) -> Dict:
    """
    Compare candidate's detected education against explicit or JD-extracted education requirements.
    Never assigns a fixed score when the job requirement is unavailable.
    """
    edu_text = " \n ".join(e.get("raw", "") for e in education_entries) if education_entries else resume_text
    candidate_degree = _detect_degree(edu_text)
    candidate_fields = _detect_fields(edu_text)
    graduation_year = _detect_year(edu_text) if education_entries else None

    # Requirement from explicit form field first, otherwise JD text
    req_source = (explicit_requirement or "").strip()
    req_degree = _detect_degree(req_source) if req_source else None
    req_fields = _detect_fields(req_source) if req_source else []

    if req_degree is None and not req_fields:
        req_degree = _detect_degree(job_text or "")
        req_fields = _detect_fields(job_text or "")

    candidate_summary = {
        "highest_degree": candidate_degree["label"] if candidate_degree else None,
        "degree_level": candidate_degree["level"] if candidate_degree else None,
        "fields": candidate_fields,
        "graduation_year": graduation_year,
    }

    if req_degree is None:
        return {
            "education_available": False,
            "education_score": None,
            "required_degree": None,
            "required_fields": req_fields,
            "candidate": candidate_summary,
            "status": "requirement_not_specified",
            "note": "No explicit degree requirement was found in the job description or form input.",
        }

    if candidate_degree is None:
        return {
            "education_available": False,
            "education_score": None,
            "required_degree": req_degree["label"],
            "required_fields": req_fields,
            "candidate": candidate_summary,
            "status": "candidate_education_not_detected",
            "note": (
                f"Job specifies {req_degree['label']}, but no matching degree credential "
                "was detected in the resume."
            ),
        }

    # Compare degree level (0.75 weight) and field relevance (0.25 weight when specified)
    if candidate_degree["level"] >= req_degree["level"]:
        level_score = 1.0
    elif candidate_degree["level"] == req_degree["level"] - 1:
        level_score = 0.65
    else:
        level_score = 0.35

    if req_fields:
        field_match = any(f in candidate_fields for f in req_fields)
        field_score = 1.0 if field_match else 0.5
        final_score = round(0.75 * level_score + 0.25 * field_score, 4)
        status = "meets_requirement" if (level_score >= 1.0 and field_match) else "partial_match"
    else:
        final_score = round(level_score, 4)
        status = "meets_requirement" if level_score >= 1.0 else "below_requirement"

    note = f"Detected {candidate_degree['label']}" + (
        f" ({', '.join(f.title() for f in candidate_fields)})" if candidate_fields else ""
    ) + f" vs required {req_degree['label']}."

    return {
        "education_available": True,
        "education_score": final_score,
        "required_degree": req_degree["label"],
        "required_fields": req_fields,
        "candidate": candidate_summary,
        "status": status,
        "note": note,
    }
