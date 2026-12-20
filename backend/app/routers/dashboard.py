from collections import Counter, defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database import get_db
from app.models import Analysis, LearningProgress, Recommendation, Resume, User

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    analyses = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.asc())
        .all()
    )
    recommendations = db.query(Recommendation).filter(Recommendation.user_id == current_user.id).all()
    progress_rows = db.query(LearningProgress).filter(LearningProgress.user_id == current_user.id).all()

    scores = [a.overall_score for a in analyses]
    avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0
    max_score = round(max(scores), 2) if scores else 0.0

    unique_missing = {
        s["name"]
        for a in analyses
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

    next_actions = []
    if not resumes:
        next_actions.append({"title": "Upload your first resume", "route": "/resumes", "priority": "High"})
    elif not analyses:
        next_actions.append({"title": "Run your first job description analysis", "route": "/analysis", "priority": "High"})
    else:
        if unique_missing:
            next_actions.append({
                "title": f"Explore learning resources for {len(unique_missing)} missing skill(s)",
                "route": "/recommendations",
                "priority": "High",
            })
        next_actions.append({
            "title": "Ask the Career Advisor to explain your latest results",
            "route": "/advisor",
            "priority": "Medium",
        })
        next_actions.append({
            "title": "Download your latest PDF analysis report",
            "route": f"/analysis/{analyses[-1].id}",
            "priority": "Low",
        })

    return {
        "total_resumes": len(resumes),
        "total_analyses": len(analyses),
        "average_score": avg_score,
        "highest_score": max_score,
        "missing_skills_count": len(unique_missing),
        "recommendations_count": len(recommendations),
        "completed_recommendations": completed_recs,
        "in_progress_recommendations": in_progress_recs,
        "learning_progress_pct": avg_learning_pct,
        "next_actions": next_actions,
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

    # 1. Match score history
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

    # 2. Skills distribution by category from user's uploaded resumes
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

    # 3. Matched vs Missing skills per analysis (latest 8)
    matched_vs_missing = [
        {
            "label": (a.job_description.job_title[:18] if a.job_description else f"#{a.id}"),
            "matched": len(a.matched_skills or []),
            "missing": len(a.missing_skills or []),
        }
        for a in analyses[-8:]
    ]

    # 4. Analysis activity by date
    activity_map = defaultdict(int)
    for a in analyses:
        activity_map[a.created_at.strftime("%Y-%m-%d")] += 1
    activity_series = [
        {"date": d, "count": activity_map[d]}
        for d in sorted(activity_map.keys())
    ]

    return {
        "score_history": score_history,
        "skills_distribution": skills_distribution,
        "matched_vs_missing": matched_vs_missing,
        "activity_series": activity_series,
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
    }
