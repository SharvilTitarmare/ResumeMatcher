import re
from typing import Dict, List

from app.core.config import settings

STRONG_ACTION_VERBS = [
    "developed", "implemented", "designed", "optimized", "automated",
    "managed", "created", "improved", "analyzed", "deployed", "integrated",
    "built", "engineered", "architected", "led", "delivered", "reduced",
    "increased", "launched", "migrated", "streamlined", "mentored", "tested",
]

REQUIRED_SECTIONS = ["summary", "skills", "experience", "education", "projects"]


def analyze_ats(
    resume_text: str,
    personal_info: Dict,
    sections_detected: List[str],
    missing_skills: List[Dict],
    keyword_details: Dict,
) -> Dict:
    """
    Rule-based heuristic ATS readiness analyzer.
    Explicitly represents an internal heuristic — not a proprietary vendor ATS score.
    """
    lower = (resume_text or "").lower()
    words = re.findall(r"[A-Za-z0-9]+", resume_text or "")
    word_count = len(words)

    feedback: List[Dict] = []
    score = 100.0

    # 1. Contact Information check
    missing_contact = []
    if not personal_info.get("email"):
        missing_contact.append("email address")
    if not personal_info.get("phone"):
        missing_contact.append("phone number")
    if missing_contact:
        score -= 10
        feedback.append({
            "category": "Contact Info",
            "issue": f"Missing {', '.join(missing_contact)}",
            "suggestion": f"Add a clearly visible {', '.join(missing_contact)} at the top of your resume so recruiters can reach you.",
            "priority": "High",
        })

    # 2. Standard Resume Sections check
    sec_set = set(sections_detected or [])
    for sec in ("skills", "education", "experience"):
        if sec not in sec_set:
            score -= 8
            feedback.append({
                "category": "Structure",
                "issue": f"Missing standard '{sec.title()}' section heading",
                "suggestion": f"Include a clearly labeled '{sec.title()}' heading so automated parsers can categorize your background.",
                "priority": "High",
            })
    if "summary" not in sec_set:
        score -= 4
        feedback.append({
            "category": "Structure",
            "issue": "No professional summary heading detected",
            "suggestion": "Consider adding a concise 2-3 sentence Professional Summary tailored to the target role.",
            "priority": "Low",
        })
    if "projects" not in sec_set:
        score -= 2
        feedback.append({
            "category": "Structure",
            "issue": "No dedicated 'Projects' section detected",
            "suggestion": "If applicable, add a Projects section highlighting practical work relevant to the role.",
            "priority": "Low",
        })

    # 3. Missing Keywords & Skills check
    missing_skill_names = [s["name"] for s in (missing_skills or [])[:8]]
    if missing_skill_names:
        penalty = min(24, len(missing_skill_names) * 3.5)
        score -= penalty
        feedback.append({
            "category": "Keywords",
            "issue": f"Missing {len(missing_skills)} job-related skill(s)",
            "suggestion": (
                f"Only if you genuinely have experience with them, consider reflecting: "
                f"{', '.join(missing_skill_names)} naturally within your Skills, Experience, or Projects sections."
            ),
            "priority": "High",
        })

    coverage_pct = keyword_details.get("keyword_coverage_pct", 0.0) if keyword_details else 0.0
    if keyword_details and keyword_details.get("total_keywords", 0) > 0 and coverage_pct < 50:
        score -= 10
        missing_kw = [k["keyword"] for k in keyword_details.get("missing_keywords", [])[:6]]
        feedback.append({
            "category": "Keyword Coverage",
            "issue": f"Low job keyword coverage ({coverage_pct}%)",
            "suggestion": (
                "Mirror relevant role terminology where accurate. Unmatched high-weight terms include: "
                + (", ".join(missing_kw) if missing_kw else "review the Keyword Overlap table.")
            ),
            "priority": "Medium",
        })

    # 4. Quantifiable Achievements check
    metrics = re.findall(
        r"(?:\b\d+(?:\.\d+)?\s*%|\$\s?\d+[,\d]*(?:\.\d+)?[kKmMbB]?|\b\d+\s*\+?\s*(?:users|clients|customers|endpoints|apis|projects|team|engineers|members|requests|ms|seconds|hours|days|weeks|months|records|models)\b)",
        resume_text or "",
        re.IGNORECASE,
    )
    if len(metrics) < 2:
        score -= 10
        feedback.append({
            "category": "Achievements",
            "issue": f"Few quantifiable achievements detected ({len(metrics)} found)",
            "suggestion": (
                "Where truthful, quantify your impact using metrics (e.g., percentage improvements, "
                "users served, latency reduced, or number of modules/APIs delivered). Never invent metrics."
            ),
            "priority": "Medium",
        })

    # 5. Action Verbs check
    found_verbs = sorted({v for v in STRONG_ACTION_VERBS if re.search(rf"\b{v}\b", lower)})
    if len(found_verbs) < 4:
        score -= 8
        suggested = [v for v in STRONG_ACTION_VERBS if v not in found_verbs][:6]
        feedback.append({
            "category": "Action Verbs",
            "issue": f"Limited strong action verbs detected ({len(found_verbs)} found)",
            "suggestion": f"Start experience bullet points with strong verbs such as: {', '.join(suggested)}.",
            "priority": "Medium",
        })

    # 6. Resume Length check (configurable thresholds)
    if word_count < settings.ATS_MIN_WORD_COUNT:
        score -= 12
        feedback.append({
            "category": "Length",
            "issue": f"Resume appears brief ({word_count} words; threshold min {settings.ATS_MIN_WORD_COUNT})",
            "suggestion": "Expand on technical responsibilities, tools used, and measurable project outcomes.",
            "priority": "Medium",
        })
    elif word_count < settings.ATS_OPTIMAL_MIN_WORDS:
        score -= 4
        feedback.append({
            "category": "Length",
            "issue": f"Resume is slightly concise ({word_count} words)",
            "suggestion": f"Aim for roughly {settings.ATS_OPTIMAL_MIN_WORDS}-{settings.ATS_OPTIMAL_MAX_WORDS} words for detailed roles, tailored to experience level.",
            "priority": "Low",
        })
    elif word_count > settings.ATS_OPTIMAL_MAX_WORDS:
        score -= 6
        feedback.append({
            "category": "Length",
            "issue": f"Resume is lengthy ({word_count} words; suggested max {settings.ATS_OPTIMAL_MAX_WORDS})",
            "suggestion": "Trim less relevant older details to keep key skills and recent accomplishments scannable.",
            "priority": "Low",
        })

    # 7. Formatting / Readability heuristics
    bullet_lines = len(re.findall(r"(?m)^\s*[-*•]\s+", resume_text or ""))
    if bullet_lines < 3:
        score -= 5
        feedback.append({
            "category": "Formatting",
            "issue": "Few bullet points detected",
            "suggestion": "Use concise bullet points under experience and projects rather than long dense paragraphs.",
            "priority": "Low",
        })

    final_score = round(min(max(score, 0.0), 100.0), 1)
    if not feedback:
        feedback.append({
            "category": "Overall",
            "issue": "No major heuristic issues detected",
            "suggestion": "Your resume covers standard sections, contact info, keywords, action verbs, and length heuristics. Double-check visual layout and factual accuracy before applying.",
            "priority": "Low",
        })

    return {
        "ats_score": final_score,
        "disclaimer": (
            "Internal rule-based ATS heuristic score. It is not affiliated with any vendor ATS "
            "and does not guarantee passing automated screening."
        ),
        "metrics": {
            "word_count": word_count,
            "sections_detected": sorted(sec_set),
            "action_verbs_found": found_verbs,
            "quantifiable_mentions": len(metrics),
            "bullet_points_detected": bullet_lines,
            "keyword_coverage_pct": coverage_pct,
        },
        "feedback": feedback,
    }
