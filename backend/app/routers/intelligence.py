from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models import Resume, User
from app.utils.ml_pipeline import (
    classify_resume,
    extract_esco_skills,
    get_category_mappings,
    get_esco_occupation_detail,
    get_full_evaluation_report,
    get_pipeline_status,
    recommend_esco_occupations,
    search_esco_occupations,
    search_esco_skills,
)

router = APIRouter(prefix="/intelligence", tags=["AI Intelligence & ESCO"])


class ClassifyTextRequest(BaseModel):
    resume_id: Optional[int] = None
    text: Optional[str] = Field(default=None, max_length=100000)
    top_k: int = Field(default=5, ge=1, le=24)


@router.get("/status")
def intelligence_status():
    """Public health/status summary of trained classifier & ESCO KB."""
    return get_pipeline_status()


@router.get("/model-metrics")
def model_metrics(current_user: User = Depends(get_current_user)):
    """Return actual verified training & evaluation metrics from Phase 6."""
    report = get_full_evaluation_report()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation metrics report not found. Run training/train_models.py first.",
        )
    return report


@router.post("/classify")
def classify_resume_endpoint(
    payload: ClassifyTextRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = payload.text or ""
    if payload.resume_id is not None:
        resume = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        text = resume.raw_text

    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a valid resume_id or non-empty resume text.",
        )
    return classify_resume(text, top_k=payload.top_k)


@router.post("/analyze-resume/{resume_id}")
def full_resume_intelligence(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Full AI pipeline for an uploaded resume:
      1. ML Resume Category Classification (24 categories + top-5 probabilities)
      2. SkillMatch curated tech skills (already extracted on upload)
      3. ESCO v1.0.8 standardized skill & synonym extraction (13,485 skills)
      4. ESCO occupation recommendations & essential skill gap analysis (2,942 occupations)
    """
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    classification = classify_resume(resume.raw_text, top_k=5)
    predicted_cat = classification.get("predicted_category") if classification.get("available") else None

    esco_skills = extract_esco_skills(resume.raw_text, max_skills=60)
    occupations = recommend_esco_occupations(
        esco_skills, predicted_category=predicted_cat, top_k=8
    )

    cat_mappings = get_category_mappings()
    category_esco_info = cat_mappings.get(predicted_cat) if predicted_cat else None

    skill_types = {"skill/competence": 0, "knowledge": 0}
    reuse_levels = {}
    for sk in esco_skills:
        st = sk.get("skill_type", "skill/competence")
        skill_types[st] = skill_types.get(st, 0) + 1
        rl = sk.get("reuse_level", "sector-specific")
        reuse_levels[rl] = reuse_levels.get(rl, 0) + 1

    return {
        "resume": {
            "id": resume.id,
            "filename": resume.filename,
            "file_type": resume.file_type,
            "personal_information": resume.personal_information,
            "extracted_education": resume.extracted_education,
            "extracted_experience": resume.extracted_experience,
            "extracted_projects": resume.extracted_projects,
            "extracted_certifications": resume.extracted_certifications,
            "curated_skills": resume.extracted_skills,
        },
        "classification": classification,
        "category_esco_mapping": category_esco_info,
        "esco_skills": esco_skills,
        "esco_skill_summary": {
            "total_extracted": len(esco_skills),
            "by_type": skill_types,
            "by_reuse_level": reuse_levels,
        },
        "occupation_recommendations": occupations,
        "scope_disclaimer": (
            "Category predictions come from a classifier trained on Kaggle Resume.csv (24 broad categories). "
            "Occupation recommendations are ranked strictly by IDF-weighted overlap of extracted ESCO skills "
            "against ESCO essential (75%) and optional (25%) skill lists — NOT a supervised job-matching model."
        ),
    }


@router.get("/esco/skills")
def esco_skills_search(
    q: str = Query(default="", max_length=120),
    skill_type: Optional[str] = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
):
    items = search_esco_skills(q, skill_type=skill_type, limit=limit)
    return {"query": q, "count": len(items), "results": items}


@router.get("/esco/occupations")
def esco_occupations_search(
    q: str = Query(default="", max_length=120),
    isco_prefix: Optional[str] = Query(default=None, max_length=10),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
):
    items = search_esco_occupations(q, isco_prefix=isco_prefix, limit=limit)
    return {"query": q, "isco_prefix": isco_prefix, "count": len(items), "results": items}


@router.get("/esco/occupations/{occ_id}")
def esco_occupation_detail(
    occ_id: str,
    current_user: User = Depends(get_current_user),
):
    detail = get_esco_occupation_detail(occ_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ESCO occupation not found.")
    return detail


@router.get("/esco/categories")
def esco_categories(current_user: User = Depends(get_current_user)):
    mappings = get_category_mappings()
    return {"count": len(mappings), "mappings": mappings}
