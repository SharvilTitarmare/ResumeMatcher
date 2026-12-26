from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, log_activity
from app.database import get_db
from app.models import Resume, ResumeAnalysis, SavedOccupation, User, UserProfile
from app.schemas import MessageResponse, SaveOccupationRequest, SavedOccupationOut
from app.utils.ml_pipeline import (
    extract_esco_skills,
    recommend_esco_occupations,
    search_esco_occupations,
)

router = APIRouter(prefix="/career", tags=["Career Recommendations & Saved Occupations"])


@router.get("/recommendations")
def get_personalized_recommendations(
    top_k: int = Query(default=10, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Generate personalized ESCO occupation recommendations combining:
      1. User's saved profile technical skills & preferred roles / career interests
      2. Latest uploaded resume text & extracted ESCO skills
    Clearly notes that these are ESCO taxonomy recommendations, NOT live job vacancies.
    """
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    latest_ra = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.user_id == current_user.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )

    profile_skills = list(profile.technical_skills or []) if profile else []
    profile_roles = list(profile.preferred_roles or []) if profile else []
    profile_interests = list(profile.career_interests or []) if profile else []

    combined_text_parts = []
    if latest_resume and latest_resume.raw_text:
        combined_text_parts.append(latest_resume.raw_text)
    if profile_skills:
        combined_text_parts.append(" ".join(profile_skills))
    if profile_roles:
        combined_text_parts.append(" ".join(profile_roles))
    if profile_interests:
        combined_text_parts.append(" ".join(profile_interests))

    combined_text = "\n".join(combined_text_parts)
    esco_skills = extract_esco_skills(combined_text, max_skills=80) if combined_text.strip() else []
    predicted_cat = latest_ra.predicted_category if latest_ra else None

    recs = recommend_esco_occupations(esco_skills, predicted_category=predicted_cat, top_k=top_k)

    # Mark which ones are already saved by this user
    saved_ids = {
        row.esco_occupation_id
        for row in db.query(SavedOccupation).filter(SavedOccupation.user_id == current_user.id).all()
    }
    for r in recs:
        r["is_saved"] = r["id"] in saved_ids

    # Aggregate top missing essential skills across top 5 recommended occupations
    gap_counts = {}
    for occ in recs[:5]:
        for sk in occ.get("missing_essential_skills", []):
            lbl = sk["label"]
            gap_counts[lbl] = gap_counts.get(lbl, 0) + 1
    suggested_skills = [
        {"skill": lbl, "recommended_by_count": cnt}
        for lbl, cnt in sorted(gap_counts.items(), key=lambda x: (-x[1], x[0]))[:12]
    ]

    return {
        "has_profile_skills": bool(profile_skills),
        "has_resume": latest_resume is not None,
        "predicted_category": predicted_cat,
        "profile_skills": profile_skills,
        "preferred_roles": profile_roles,
        "career_interests": profile_interests,
        "extracted_esco_skills": esco_skills[:40],
        "recommendations": recs,
        "suggested_skills_to_learn": suggested_skills,
        "disclaimer": (
            "Recommendations are computed from the ESCO v1.0.8 occupation & skill taxonomy using "
            "IDF-weighted essential/optional skill overlap. They do not represent live job vacancies "
            "or a supervised resume-to-job-description matching model."
        ),
    }


@router.get("/occupations")
def discover_occupations(
    q: str = Query(default="", max_length=120),
    isco_prefix: Optional[str] = Query(default=None, max_length=10),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    results = search_esco_occupations(q, isco_prefix=isco_prefix, limit=limit)
    saved_ids = {
        row.esco_occupation_id
        for row in db.query(SavedOccupation).filter(SavedOccupation.user_id == current_user.id).all()
    }
    for item in results:
        item["is_saved"] = item["id"] in saved_ids
    return {"query": q, "count": len(results), "results": results}


@router.post("/saved", response_model=SavedOccupationOut, status_code=status.HTTP_201_CREATED)
def save_occupation(
    payload: SaveOccupationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(SavedOccupation)
        .filter(
            SavedOccupation.user_id == current_user.id,
            SavedOccupation.esco_occupation_id == payload.esco_occupation_id,
        )
        .first()
    )
    if existing:
        return existing

    entry = SavedOccupation(
        user_id=current_user.id,
        occupation_name=payload.occupation_name.strip(),
        esco_occupation_id=payload.esco_occupation_id.strip(),
        isco_group=(payload.isco_group or "").strip(),
        description=(payload.description or "").strip(),
        required_skills=payload.required_skills,
    )
    db.add(entry)
    log_activity(db, current_user.id, "save_occupation", f"Saved occupation: {entry.occupation_name}")
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/saved", response_model=List[SavedOccupationOut])
def list_saved_occupations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(SavedOccupation)
        .filter(SavedOccupation.user_id == current_user.id)
        .order_by(SavedOccupation.saved_at.desc())
        .all()
    )


@router.delete("/saved/{saved_id}", response_model=MessageResponse)
def remove_saved_occupation(
    saved_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = (
        db.query(SavedOccupation)
        .filter(SavedOccupation.id == saved_id, SavedOccupation.user_id == current_user.id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved occupation not found.")
    name = entry.occupation_name
    db.delete(entry)
    log_activity(db, current_user.id, "remove_occupation", f"Removed saved occupation: {name}")
    db.commit()
    return MessageResponse(message="Saved occupation removed.")
