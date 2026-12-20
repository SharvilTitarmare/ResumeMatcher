from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database import get_db
from app.models import Analysis, LearningProgress, Recommendation, User
from app.schemas import (
    LearningProgressOut,
    LearningProgressUpdate,
    RecommendationGenerateRequest,
    RecommendationOut,
)
from app.utils.course_recommender import build_learning_roadmap, generate_skill_resources

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.get("/", response_model=List[RecommendationOut])
def list_recommendations(
    analysis_id: Optional[int] = Query(default=None),
    skill_name: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Recommendation)
        .options(joinedload(Recommendation.progress))
        .filter(Recommendation.user_id == current_user.id)
    )
    if analysis_id is not None:
        q = q.filter(Recommendation.analysis_id == analysis_id)
    if skill_name:
        q = q.filter(Recommendation.skill_name.ilike(f"%{skill_name.strip()}%"))
    return q.order_by(Recommendation.phase.asc(), Recommendation.relevance_score.desc()).all()


@router.get("/roadmap")
def get_roadmap(
    analysis_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Recommendation)
        .options(joinedload(Recommendation.progress))
        .filter(Recommendation.user_id == current_user.id)
    )
    if analysis_id is not None:
        q = q.filter(Recommendation.analysis_id == analysis_id)
    recs = q.order_by(Recommendation.phase.asc(), Recommendation.relevance_score.desc()).all()
    serialized = [
        {
            "id": r.id,
            "skill_name": r.skill_name,
            "category": r.category,
            "course_title": r.course_title,
            "provider": r.provider,
            "course_url": r.course_url,
            "phase": r.phase,
            "status": r.progress.status if r.progress else "not_started",
            "progress_percentage": r.progress.progress_percentage if r.progress else 0,
        }
        for r in recs
    ]
    return {"phases": build_learning_roadmap(serialized)}


@router.post("/generate", response_model=List[RecommendationOut], status_code=status.HTTP_201_CREATED)
def generate_recommendations(
    payload: RecommendationGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    skills_to_generate: List[str] = []
    analysis_id = payload.analysis_id

    if analysis_id is not None:
        analysis = (
            db.query(Analysis)
            .filter(Analysis.id == analysis_id, Analysis.user_id == current_user.id)
            .first()
        )
        if not analysis:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
        skills_to_generate = [s["name"] for s in (analysis.missing_skills or [])]
    elif payload.skills:
        skills_to_generate = [s.strip() for s in payload.skills if s and s.strip()]
    else:
        latest = (
            db.query(Analysis)
            .filter(Analysis.user_id == current_user.id)
            .order_by(Analysis.created_at.desc())
            .first()
        )
        if latest:
            analysis_id = latest.id
            skills_to_generate = [s["name"] for s in (latest.missing_skills or [])]

    if not skills_to_generate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No missing skills found. Provide skills or run an analysis first.",
        )

    preferred_providers = (current_user.learning_preferences or {}).get("preferred_providers", [])
    existing_keys = {
        (r.analysis_id, r.skill_name.lower(), r.provider.lower())
        for r in db.query(Recommendation).filter(Recommendation.user_id == current_user.id).all()
    }

    created: List[Recommendation] = []
    for skill in skills_to_generate[:12]:
        resources = generate_skill_resources(skill, preferred_providers=preferred_providers)
        for res in resources:
            key = (analysis_id, res["skill_name"].lower(), res["provider"].lower())
            if key in existing_keys:
                continue
            existing_keys.add(key)
            rec = Recommendation(
                user_id=current_user.id,
                analysis_id=analysis_id,
                skill_name=res["skill_name"],
                category=res["category"],
                course_title=res["course_title"],
                provider=res["provider"],
                course_url=res["course_url"],
                resource_type=res["resource_type"],
                description=res["description"],
                verified_price=None,
                verified_duration=None,
                verified_rating=None,
                relevance_score=res["relevance_score"],
                phase=res["phase"],
            )
            db.add(rec)
            created.append(rec)

    db.commit()
    for rec in created:
        db.refresh(rec)
    return created


@router.get("/{skill_name}")
def get_recommendations_for_skill(
    skill_name: str,
    current_user: User = Depends(get_current_user),
):
    preferred_providers = (current_user.learning_preferences or {}).get("preferred_providers", [])
    resources = generate_skill_resources(skill_name, preferred_providers=preferred_providers)
    return {
        "skill_name": skill_name,
        "note": "Prices, durations, and ratings are intentionally omitted unless verified via a live provider API.",
        "resources": resources,
    }


@router.post("/{recommendation_id}/progress", response_model=LearningProgressOut)
def update_learning_progress(
    recommendation_id: int,
    payload: LearningProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(Recommendation)
        .filter(Recommendation.id == recommendation_id, Recommendation.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found.")

    progress = (
        db.query(LearningProgress)
        .filter(
            LearningProgress.recommendation_id == rec.id,
            LearningProgress.user_id == current_user.id,
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    pct = 100 if payload.status == "completed" else (0 if payload.status == "not_started" else payload.progress_percentage)

    if not progress:
        progress = LearningProgress(
            user_id=current_user.id,
            recommendation_id=rec.id,
            status=payload.status,
            progress_percentage=pct,
            started_at=now if payload.status in ("in_progress", "completed") else None,
            completed_at=now if payload.status == "completed" else None,
        )
        db.add(progress)
    else:
        progress.status = payload.status
        progress.progress_percentage = pct
        if payload.status in ("in_progress", "completed") and progress.started_at is None:
            progress.started_at = now
        progress.completed_at = now if payload.status == "completed" else None

    db.commit()
    db.refresh(progress)
    return progress
