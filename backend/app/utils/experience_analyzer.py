import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

_RANGE_PAT = re.compile(
    r"(?:(?P<sm>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+)?(?P<sy>(?:19|20)\d{2})"
    r"\s*(?:-|–|—|to)\s*"
    r"(?P<end>present|current|now|(?:(?P<em>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+)?(?P<ey>(?:19|20)\d{2}))",
    re.IGNORECASE,
)

_INTERN_PAT = re.compile(r"\b(intern|internship|trainee|apprentice)\b", re.IGNORECASE)
_EXPLICIT_YEARS_PAT = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:\+|plus|\s*-\s*\d+(?:\.\d+)?)?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:(?:relevant|professional|hands-on|industry|software|work)\s+)?experience",
    re.IGNORECASE,
)
_JD_REQUIRED_YEARS_PAT = re.compile(
    r"(?:minimum\s+|at\s+least\s+|requires?\s+)?(\d+(?:\.\d+)?)\s*(?:\+|plus|\s*(?:-|–|to)\s*(\d+(?:\.\d+)?))?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+[a-z\-/]+){0,3}\s+experience",
    re.IGNORECASE,
)


def _merge_intervals(intervals: List[Tuple[int, int]]) -> int:
    """Merge overlapping (start_month_index, end_month_index) intervals and return total months."""
    if not intervals:
        return 0
    sorted_iv = sorted(intervals, key=lambda x: x[0])
    merged = [sorted_iv[0]]
    for s, e in sorted_iv[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return sum(max(0, e - s) for s, e in merged)


def _parse_date_range_months(date_range: str) -> Optional[Tuple[int, int]]:
    m = _RANGE_PAT.search(date_range)
    if not m:
        return None
    sy = int(m.group("sy"))
    sm_str = (m.group("sm") or "").lower().rstrip(".")
    sm = MONTHS.get(sm_str, 1)
    end_raw = m.group("end").lower()
    now = datetime.now()
    if end_raw in {"present", "current", "now"}:
        ey, em = now.year, now.month
    else:
        ey = int(m.group("ey"))
        em_str = (m.group("em") or "").lower().rstrip(".")
        em = MONTHS.get(em_str, 12)
    start_idx = sy * 12 + sm
    end_idx = ey * 12 + em
    if end_idx < start_idx or (end_idx - start_idx) > 600:
        return None
    return (start_idx, max(end_idx, start_idx + 1))


def extract_candidate_experience(experience_entries: List[Dict], raw_text: str) -> Dict:
    """
    Separate full-time professional experience from internship experience.
    Never conflates internships with full-time work, and never invents missing years.
    """
    full_time_intervals: List[Tuple[int, int]] = []
    internship_intervals: List[Tuple[int, int]] = []
    roles: List[Dict] = []

    for entry in experience_entries:
        title_line = entry.get("title_line", "")
        date_range = entry.get("date_range", "")
        is_intern = bool(entry.get("is_internship") or _INTERN_PAT.search(title_line))
        iv = _parse_date_range_months(date_range or title_line)
        duration_months = (iv[1] - iv[0]) if iv else None
        if iv:
            if is_intern:
                internship_intervals.append(iv)
            else:
                full_time_intervals.append(iv)
        roles.append({
            "role": title_line,
            "date_range": date_range,
            "type": "internship" if is_intern else "full_time",
            "duration_months": duration_months,
        })

    ft_months = _merge_intervals(full_time_intervals)
    intern_months = _merge_intervals(internship_intervals)

    # Also check explicit statement (e.g., "3+ years of experience") only if no intervals found
    explicit_years: Optional[float] = None
    m = _EXPLICIT_YEARS_PAT.search(raw_text)
    if m:
        try:
            explicit_years = float(m.group(1))
        except ValueError:
            explicit_years = None

    if ft_months > 0:
        ft_years = round(ft_months / 12.0, 2)
        source = "date_ranges"
    elif explicit_years is not None:
        ft_years = explicit_years
        source = "explicit_statement"
    else:
        ft_years = None
        source = "not_detected"

    return {
        "full_time_years": ft_years,
        "internship_years": round(intern_months / 12.0, 2) if intern_months > 0 else 0.0,
        "full_time_months": ft_months,
        "internship_months": intern_months,
        "roles": roles,
        "detection_source": source,
    }


def extract_required_experience_years(explicit_input: str, job_text: str) -> Optional[float]:
    """Extract required minimum years of experience from user input or job description text."""
    for source in (explicit_input or "", job_text or ""):
        if not source.strip():
            continue
        # Handle "fresher", "entry level", "0 years" explicitly
        if re.search(r"\b(fresher|entry[\s\-]level|no\s+experience\s+required|0\s*(?:years?|yrs?))\b", source, re.IGNORECASE):
            return 0.0
        # Numeric input like "3" or "2-4 years"
        direct = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(?:\+|-\s*\d+(?:\.\d+)?)?\s*(?:years?|yrs?)?\s*$", source, re.IGNORECASE)
        if direct:
            return float(direct.group(1))
        m = _JD_REQUIRED_YEARS_PAT.search(source)
        if m:
            return float(m.group(1))
    return None


def analyze_experience(
    experience_entries: List[Dict],
    resume_text: str,
    explicit_requirement: str,
    job_text: str,
) -> Dict:
    """
    Compare candidate full-time experience against extracted job requirement.
    Returns experience_available=False and experience_score=None if requirement or candidate data is unavailable.
    """
    candidate = extract_candidate_experience(experience_entries, resume_text)
    required_years = extract_required_experience_years(explicit_requirement, job_text)

    if required_years is None:
        return {
            "experience_available": False,
            "experience_score": None,
            "required_years": None,
            "candidate": candidate,
            "status": "requirement_not_specified",
            "note": "No explicit experience requirement was found in the job description or form input.",
        }

    if required_years == 0.0:
        return {
            "experience_available": True,
            "experience_score": 1.0,
            "required_years": 0.0,
            "candidate": candidate,
            "status": "entry_level_match",
            "note": "Role indicates entry-level / 0 years required.",
        }

    ft_years = candidate["full_time_years"]
    intern_years = candidate["internship_years"]

    if ft_years is None:
        if intern_years > 0:
            # Internships are NOT equated to full-time years; give honest partial credit signal
            score = round(min(0.45, (intern_years * 0.5) / required_years), 4)
            return {
                "experience_available": True,
                "experience_score": score,
                "required_years": required_years,
                "candidate": candidate,
                "status": "internship_only",
                "note": (
                    f"Only internship experience ({intern_years} yrs) was detected; "
                    f"internships are weighted separately from the {required_years} yrs full-time requirement."
                ),
            }
        return {
            "experience_available": False,
            "experience_score": None,
            "required_years": required_years,
            "candidate": candidate,
            "status": "candidate_experience_not_detected",
            "note": (
                f"Job requires ~{required_years} yrs experience, but structured experience dates "
                "could not be extracted from the resume."
            ),
        }

    ratio = ft_years / required_years
    score = round(min(1.0, max(0.0, ratio)), 4)
    if ft_years >= required_years:
        status = "meets_requirement"
        note = f"Detected ~{ft_years} yrs full-time experience, meeting the ~{required_years} yrs requirement."
    else:
        status = "below_requirement"
        note = (
            f"Detected ~{ft_years} yrs full-time experience vs ~{required_years} yrs required"
            + (f" (plus ~{intern_years} yrs internship tracked separately)." if intern_years > 0 else ".")
        )

    return {
        "experience_available": True,
        "experience_score": score,
        "required_years": required_years,
        "candidate": candidate,
        "status": status,
        "note": note,
    }
