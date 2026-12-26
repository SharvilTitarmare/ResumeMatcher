from collections import Counter, defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database import get_db
from app.models import (
    ActivityHistory,
    Analysis,
    LearningProgress,
    Recommendation,
    Resume,
    ResumeAnalysis,
    SavedOccupation,
    User,
    UserProfile,
)
from app.routers.profile import compute_profile_completion, ensure_profile

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.created_at.desc()).all()
    jd_analyses = db.query(Analysis).filter(Analysis.user_id == current_user.id).order_by(Analysis.created_at.asc()).all()
    ai_analyses = (
        db.query(ResumeAnalysis)
        .options(joinedload(ResumeAnalysis.resume))
        .filter(ResumeAnalysis.user_id == current_user.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .all()
    )
    saved_occs = db.query(SavedOccupation).filter(SavedOccupation.user_id == current_user.id).all()
    recommendations = db.query(Recommendation).filter(Recommendation.user_id == current_user.id).all()
    progress_rows = db.query(LearningProgress).filter(LearningProgress.user_id == current_user.id).all()
    profile = ensure_profile(db, current_user)
    activities = (
        db.query(ActivityHistory)
        .filter(ActivityHistory.user_id == current_user.id)
        .order_by(ActivityHistory.created_at.desc())
        .limit(8)
        .all()
    )
    db.commit()

    scores = [a.overall_score for a in jd_analyses]
    avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0
    max_score = round(max(scores), 2) if scores else 0.0

    # Unique extracted skills across user's resumes + profile skills
    unique_skills = set()
    for r in resumes:
        for s in (r.extracted_skills or []):
            if isinstance(s, dict) and s.get("name"):
                unique_skills.add(s["name"])
    for sk in (profile.technical_skills or []):
        if isinstance(sk, str) and sk.strip():
            unique_skills.add(sk.strip())

    latest_ai = ai_analyses[0] if ai_analyses else None
    unique_missing = {
        s["name"]
        for a in jd_analyses
        for s in (a.missing_skills or [])
        if isinstance(s, dict) and s.get("name")
    }

    completed_recs = sum(1 for p in progress_rows if p.status == "completed")
    in_progress_recs = sum(1 for p in progress_rows if p.status == "in_progress")
    avg_learning_pct = (
        round(sum(p.progress_percentage for p in progress_rows) / len(recommendations), 1)
        if recommendations
        else 0.0
    )

    completion = compute_profile_completion(current_user, profile)

    next_actions = []
    if completion["percentage"] < 70:
        next_actions.append({"title": f"Complete your profile ({completion['percentage']}% done)", "route": "/profile", "priority": "Medium"})
    if not resumes:
        next_actions.append({"title": "Upload your first resume", "route": "/resumes", "priority": "High"})
    elif not ai_analyses:
        next_actions.append({"title": "Run AI Resume Insights (category + ESCO skills)", "route": "/insights", "priority": "High"})
    if resumes and not jd_analyses:
        next_actions.append({"title": "Compare your resume against a Job Description", "route": "/analysis", "priority": "Medium"})
    if latest_ai and not saved_occs:
        next_actions.append({"title": "Save your favorite ESCO occupation recommendations", "route": "/career", "priority": "Low"})

    return {
        "total_resumes": len(resumes),
        "total_analyses": len(jd_analyses),
        "persisted_ai_analyses": len(ai_analyses),
        "total_extracted_skills": len(unique_skills),
        "saved_occupations_count": len(saved_occs),
        "average_score": avg_score,
        "highest_score": max_score,
        "missing_skills_count": len(unique_missing),
        "recommendations_count": len(recommendations),
        "completed_recommendations": completed_recs,
        "in_progress_recommendations": in_progress_recs,
        "learning_progress_pct": avg_learning_pct,
        "profile_completion": completion,
        "onboarding_completed": bool(current_user.onboarding_completed),
        "career_intelligence": {
            "latest_predicted_category": latest_ai.predicted_category if latest_ai else None,
            "latest_confidence_pct": round((latest_ai.confidence or 0) * 100, 1) if (latest_ai and latest_ai.confidence is not None) else None,
            "top_extracted_skills": sorted(unique_skills)[:12],
            "recommended_occupations": (latest_ai.recommended_occupations or [])[:4] if latest_ai else [],
            "identified_skill_gaps": (latest_ai.identified_skill_gaps or [])[:8] if latest_ai else [],
            "latest_analyzed_resume": latest_ai.resume.filename if (latest_ai and latest_ai.resume) else None,
        },
        "recent_activities": [
            {
                "id": act.id,
                "activity_type": act.activity_type,
                "activity_description": act.activity_description,
                "created_at": act.created_at,
            }
            for act in activities
        ],
        "next_actions": next_actions[:4],
    }


@router.get("/analytics")
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    analyses = (
        db.query(Analysis)
        .options(joinedload(Analysis.job_description))
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.asc())
        .all()
    )
    ai_analyses = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.user_id == current_user.id)
        .order_by(ResumeAnalysis.created_at.asc())
        .all()
    )

    score_history = [
        {
            "analysis_id": a.id,
            "date": a.created_at.strftime("%Y-%m-%d"),
            "label": (a.job_description.job_title[:22] if a.job_description else f"Analysis #{a.id}"),
            "overall_score": a.overall_score,
            "ats_score": a.ats_score,
        }
        for a in analyses
    ]

    cat_counts: Counter = Counter()
    seen_skill_names = set()
    for r in resumes:
        for s in (r.extracted_skills or []):
            name = s.get("name")
            if name and name not in seen_skill_names:
                seen_skill_names.add(name)
                cat_counts[s.get("category", "General")] += 1
    skills_distribution = [
        {"category": cat, "count": cnt}
        for cat, cnt in cat_counts.most_common()
    ]

    matched_vs_missing = [
        {
            "label": (a.job_description.job_title[:18] if a.job_description else f"#{a.id}"),
            "matched": len(a.matched_skills or []),
            "missing": len(a.missing_skills or []),
        }
        for a in analyses[-8:]
    ]

    activity_map = defaultdict(int)
    for a in analyses:
        activity_map[a.created_at.strftime("%Y-%m-%d")] += 1
    for ra in ai_analyses:
        activity_map[ra.created_at.strftime("%Y-%m-%d")] += 1
    activity_series = [
        {"date": d, "count": activity_map[d]}
        for d in sorted(activity_map.keys())
    ]

    # Top ESCO skill gaps & recommended occupations for career intelligence charts
    latest_ai = ai_analyses[-1] if ai_analyses else None
    occ_scores = [
        {"label": o["label"][:24], "score": o["alignment_score"]}
        for o in (latest_ai.recommended_occupations or [])[:6]
    ] if latest_ai else []
    gap_bars = [
        {"skill": g["skill"][:24], "count": g["recommended_by_count"]}
        for g in (latest_ai.identified_skill_gaps or [])[:8]
    ] if latest_ai else []

    return {
        "score_history": score_history,
        "skills_distribution": skills_distribution,
        "matched_vs_missing": matched_vs_missing,
        "activity_series": activity_series,
        "occupation_alignment": occ_scores,
        "skill_gaps": gap_bars,
    }


@router.get("/recent-activity")
def get_recent_activity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recent_resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .limit(5)
        .all()
    )
    recent_analyses = (
        db.query(Analysis)
        .options(joinedload(Analysis.job_description), joinedload(Analysis.resume))
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .limit(5)
        .all()
    )
    recent_ai = (
        db.query(ResumeAnalysis)
        .options(joinedload(ResumeAnalysis.resume))
        .filter(ResumeAnalysis.user_id == current_user.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "recent_resumes": [
            {
                "id": r.id,
                "filename": r.filename,
                "file_type": r.file_type,
                "skills_count": len(r.extracted_skills or []),
                "created_at": r.created_at,
            }
            for r in recent_resumes
        ],
        "recent_analyses": [
            {
                "id": a.id,
                "job_title": a.job_description.job_title if a.job_description else "",
                "company_name": a.job_description.company_name if a.job_description else "",
                "resume_filename": a.resume.filename if a.resume else "",
                "overall_score": a.overall_score,
                "ats_score": a.ats_score,
                "created_at": a.created_at,
            }
            for a in recent_analyses
        ],
        "recent_ai_analyses": [
            {
                "id": ra.id,
                "resume_id": ra.resume_id,
                "resume_filename": ra.resume.filename if ra.resume else "",
                "predicted_category": ra.predicted_category,
                "confidence_pct": round((ra.confidence or 0) * 100, 1) if ra.confidence is not None else None,
                "esco_skills_count": len(ra.esco_skills or []),
                "created_at": ra.created_at,
            }
            for ra in recent_ai
        ],
    }
