import logging
from typing import Dict, List, Optional, Tuple

import requests

from app.core.config import settings

logger = logging.getLogger(__name__)


def get_llm_provider_status() -> Dict:
    """Report honestly whether an external LLM is configured and active."""
    provider = (settings.LLM_PROVIDER or "none").strip().lower()
    if provider == "gemini" and settings.GEMINI_API_KEY:
        return {"provider": "gemini", "llm_enabled": True, "model": settings.GEMINI_MODEL}
    if provider == "openai" and settings.OPENAI_API_KEY:
        return {"provider": "openai", "llm_enabled": True, "model": settings.OPENAI_MODEL}
    return {
        "provider": "rule_based_fallback",
        "llm_enabled": False,
        "model": None,
        "note": "No LLM API key configured; using transparent rule-based contextual advisor.",
    }


def _build_context_summary(context: Dict) -> str:
    parts = ["Candidate context from SkillMatch database:"]
    skills = context.get("skills", [])
    if skills:
        parts.append(f"- Resume skills ({len(skills)}): {', '.join(skills[:30])}")
    else:
        parts.append("- No resume skills uploaded yet.")

    latest = context.get("latest_analysis")
    if latest:
        parts.append(f"- Latest target job: {latest['job_title']} at {latest.get('company_name') or 'unspecified company'}")
        parts.append(f"- Overall compatibility score: {latest['overall_score']}% ({latest['category']})")
        parts.append(f"- ATS heuristic score: {latest['ats_score']}/100")
        parts.append(f"- Matched skills: {', '.join(latest['matched_skills'][:20]) or 'None'}")
        parts.append(f"- Missing skills: {', '.join(latest['missing_skills'][:20]) or 'None'}")
        if latest.get("tfidf_score") is not None:
            parts.append(f"- TF-IDF similarity: {round(latest['tfidf_score'] * 100, 1)}%")
        if latest.get("keyword_score") is not None:
            parts.append(f"- Keyword overlap: {round(latest['keyword_score'] * 100, 1)}%")
        if latest.get("semantic_available") and latest.get("semantic_score") is not None:
            parts.append(f"- Semantic similarity: {round(latest['semantic_score'] * 100, 1)}%")
        else:
            parts.append("- Semantic similarity: unavailable")
        if latest.get("experience_available") and latest.get("experience_score") is not None:
            parts.append(f"- Experience match: {round(latest['experience_score'] * 100, 1)}%")
    return "\n".join(parts)


def _call_gemini(user_message: str, context: Dict, history: List[Dict]) -> Optional[str]:
    try:
        system_ctx = (
            "You are SkillMatch Career Advisor. Provide practical, honest, concise career and resume "
            "guidance grounded ONLY in the candidate context below. Never invent credentials, metrics, "
            "or hiring guarantees.\n\n" + _build_context_summary(context)
        )
        contents = []
        for h in history[-8:]:
            role = "user" if h["role"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": h["message"]}]})
        contents.append({"role": "user", "parts": [{"text": user_message}]})

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_ctx}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.4, "maxOutputTokens": 900},
        }
        resp = requests.post(url, json=payload, timeout=25)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as exc:
        logger.warning("Gemini API call failed, falling back to rule-based advisor: %s", exc)
        return None


def _call_openai(user_message: str, context: Dict, history: List[Dict]) -> Optional[str]:
    try:
        system_ctx = (
            "You are SkillMatch Career Advisor. Provide practical, honest, concise career and resume "
            "guidance grounded ONLY in the candidate context below. Never invent credentials, metrics, "
            "or hiring guarantees.\n\n" + _build_context_summary(context)
        )
        messages = [{"role": "system", "content": system_ctx}]
        for h in history[-8:]:
            messages.append({"role": h["role"], "content": h["message"]})
        messages.append({"role": "user", "content": user_message})

        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.OPENAI_MODEL,
                "messages": messages,
                "temperature": 0.4,
                "max_tokens": 900,
            },
            timeout=25,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        logger.warning("OpenAI API call failed, falling back to rule-based advisor: %s", exc)
        return None


def _rule_based_response(user_message: str, context: Dict) -> str:
    """
    Transparent rule-based contextual advisor grounded in the user's real DB data.
    Always labeled as 'rule_based_fallback' — never presented as generative AI.
    """
    q = user_message.lower()
    latest = context.get("latest_analysis")
    skills = context.get("skills", [])
    missing = latest["missing_skills"] if latest else []
    matched = latest["matched_skills"] if latest else []
    job_title = latest["job_title"] if latest else "your target role"

    if any(k in q for k in ("why", "low", "score", "breakdown", "match")):
        if not latest:
            return (
                "You haven't run a job analysis yet. Upload a resume on the **Resumes** page, "
                "then run an analysis on **Job Analysis** so I can explain your compatibility score breakdown."
            )
        lines = [
            f"Your latest analysis for **{job_title}** scored **{latest['overall_score']}% ({latest['category']})**:",
        ]
        if latest.get("tfidf_score") is not None:
            lines.append(f"- **TF-IDF Similarity:** {round(latest['tfidf_score'] * 100, 1)}% (lexical similarity)")
        if latest.get("keyword_score") is not None:
            lines.append(f"- **Keyword Overlap:** {round(latest['keyword_score'] * 100, 1)}%")
        if latest.get("semantic_available") and latest.get("semantic_score") is not None:
            lines.append(f"- **Semantic Similarity:** {round(latest['semantic_score'] * 100, 1)}%")
        if latest.get("skill_score") is not None:
            lines.append(f"- **Skill Match:** {round(latest['skill_score'] * 100, 1)}% ({len(matched)} matched, {len(missing)} missing)")
        if latest.get("experience_available") and latest.get("experience_score") is not None:
            lines.append(f"- **Experience Match:** {round(latest['experience_score'] * 100, 1)}%")
        if missing:
            lines.append(
                f"\nThe biggest opportunity to raise your score is addressing your missing skills: "
                f"**{', '.join(missing[:6])}**."
            )
        lines.append("\n*(Note: This is an internal rule-based explanation based on your saved analysis — no external LLM is currently configured.)*")
        return "\n".join(lines)

    if any(k in q for k in ("30-day", "30 day", "roadmap", "plan", "first", "learn")):
        if not missing:
            if not latest:
                return (
                    "Upload a resume and analyze it against a target job description first so I can "
                    "build a 30-day roadmap around your actual missing skills."
                )
            return (
                f"Great news — your latest analysis for **{job_title}** had no missing catalog skills! "
                "For the next 30 days, consider deepening your existing stack, building one portfolio project "
                "with measurable results, and practicing system design & interview questions."
            )
        top = missing[:4]
        lines = [f"Here is a focused **30-day learning roadmap** based on your missing skills for **{job_title}**:"]
        for i, skill in enumerate(top, start=1):
            start_day = (i - 1) * 7 + 1
            end_day = i * 7
            lines.append(f"- **Days {start_day}–{end_day}: {skill}** — Study official documentation, complete a guided tutorial, and build a small hands-on feature.")
        lines.append("- **Days 29–30:** Consolidate work into a portfolio repo, update your resume truthfully with completed projects, and re-run SkillMatch analysis.")
        lines.append("\nVisit the **Recommendations** page for direct links and progress tracking.")
        return "\n".join(lines)

    if any(k in q for k in ("missing", "gap", "weak")):
        if not latest:
            return "No analysis found yet. Run a resume vs. job description analysis to identify your skill gaps."
        if not missing:
            return f"No catalog skill gaps were detected for **{job_title}**. Matched skills: {', '.join(matched[:10]) or 'N/A'}."
        return (
            f"For **{job_title}**, your resume is missing **{len(missing)}** detected skill(s): "
            f"**{', '.join(missing)}**.\n\n"
            "Focus first on the core technical skills repeated most often in the job description, "
            "and check the **Recommendations** page for free documentation and course search links."
        )

    if any(k in q for k in ("ats", "resume", "improve", "format")):
        if not latest:
            return (
                "General ATS-readiness tips:\n"
                "- Use standard headings: Summary, Skills, Experience, Education, Projects.\n"
                "- Include clear contact info (email and phone).\n"
                "- Use strong action verbs (Developed, Implemented, Optimized, Deployed).\n"
                "- Quantify achievements truthfully with metrics where available.\n"
                "- Upload your resume and run an analysis for tailored feedback."
            )
        top_items = (latest.get("ats_feedback_items") or [])[:5]
        lines = [f"Your latest ATS heuristic score for **{job_title}** is **{latest['ats_score']}/100**. Top priorities:"]
        for item in top_items:
            lines.append(f"- **[{item.get('priority', 'Medium')}] {item.get('category', 'General')}:** {item.get('suggestion', '')}")
        lines.append("\n*(Internal heuristic guidance, not a guarantee for any external ATS platform.)*")
        return "\n".join(lines)

    if any(k in q for k in ("interview", "prepare", "question")):
        focus = (matched[:3] + missing[:2]) if latest else skills[:4]
        focus_str = ", ".join(focus) if focus else "your core technical stack"
        return (
            f"Interview preparation tips focused on **{focus_str}**:\n"
            "1. **Review fundamentals:** Be ready to explain trade-offs, architecture, and real bugs you solved using each skill.\n"
            "2. **STAR stories:** Prepare 3–5 concise stories (Situation, Task, Action, Result) grounded in your real projects.\n"
            "3. **Address gaps honestly:** For missing skills, explain related experience and show what you are actively learning.\n"
            "4. **Mock practice:** Practice explaining one end-to-end project from your resume in 2 minutes."
        )

    if any(k in q for k in ("career", "path", "role", "data scientist", "developer")):
        skill_set = {s.lower() for s in skills}
        suggestions = []
        if {"python", "machine learning", "pandas", "numpy"} & skill_set:
            suggestions.append("**Data Science / ML Engineer** (build on Python, Scikit-learn, SQL, deployment)")
        if {"react", "javascript", "typescript", "html", "css"} & skill_set:
            suggestions.append("**Frontend / Full-Stack Developer** (pair UI skills with REST APIs, testing, Docker)")
        if {"fastapi", "django", "flask", "node.js", "sql", "postgresql"} & skill_set:
            suggestions.append("**Backend Engineer** (deepen databases, API design, CI/CD, cloud)")
        if {"docker", "kubernetes", "aws", "azure", "linux", "ci/cd"} & skill_set:
            suggestions.append("**Cloud / DevOps Engineer** (focus on IaC, observability, containers)")
        if not suggestions:
            suggestions.append("Upload a resume first so I can recommend career paths based on your actual detected skills.")
        return "Career paths aligned with your detected skills:\n- " + "\n- ".join(suggestions)

    # Default contextual summary
    if latest:
        return (
            f"I'm currently running in **rule-based contextual mode** (no LLM API key configured). "
            f"Based on your latest analysis for **{job_title}** (**{latest['overall_score']}%** match, "
            f"**{len(matched)}** matched / **{len(missing)}** missing skills), you can ask me:\n"
            "- *Why is my match score low?*\n"
            "- *Explain my missing skills*\n"
            "- *Create a 30-day learning roadmap*\n"
            "- *How can I improve my ATS compatibility?*\n"
            "- *How should I prepare for interviews?*"
        )
    return (
        "Welcome to the **SkillMatch Career Advisor** (currently in **rule-based mode** — configure "
        "`GEMINI_API_KEY` or `OPENAI_API_KEY` for generative LLM answers).\n\n"
        "Upload a resume and run a job analysis so I can personalize answers around your actual skills, "
        "scores, and missing requirements. You can also ask general questions about ATS tips, career paths, or interview prep."
    )


def generate_advisor_reply(
    user_message: str,
    context: Dict,
    history: List[Dict],
) -> Tuple[str, str]:
    """Return (reply_text, source_type) where source_type is 'gemini' | 'openai' | 'rule_based_fallback'."""
    status = get_llm_provider_status()
    if status["provider"] == "gemini":
        reply = _call_gemini(user_message, context, history)
        if reply:
            return reply, "gemini"
    elif status["provider"] == "openai":
        reply = _call_openai(user_message, context, history)
        if reply:
            return reply, "openai"
    return _rule_based_response(user_message, context), "rule_based_fallback"
