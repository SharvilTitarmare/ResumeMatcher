from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user, log_activity
from app.database import get_db
from app.models import Resume, ResumeAnalysis, User
from app.schemas import MessageResponse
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
analyses_router = APIRouter(prefix="/analyses", tags=["Persistent Resume Analyses"])


class ClassifyTextRequest(BaseModel):
    resume_id: Optional[int] = None
    text: Optional[str] = Field(default=None, max_length=100000)
    top_k: int = Field(default=5, ge=1, le=24)


def run_and_persist_resume_analysis(resume_id: int, current_user: User, db: Session) -> dict:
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
    occupations = recommend_esco_occupations(esco_skills, predicted_category=predicted_cat, top_k=8)

    cat_mappings = get_category_mappings()
    category_esco_info = cat_mappings.get(predicted_cat) if predicted_cat else None

    skill_types = {"skill/competence": 0, "knowledge": 0}
    reuse_levels = {}
    for sk in esco_skills:
        st = sk.get("skill_type", "skill/competence")
        skill_types[st] = skill_types.get(st, 0) + 1
        rl = sk.get("reuse_level", "sector-specific")
        reuse_levels[rl] = reuse_levels.get(rl, 0) + 1

    # Aggregate real missing essential skills across top 5 recommended occupations
    gap_counts = {}
    for occ in occupations[:5]:
        for ms in occ.get("missing_essential_skills", []):
            lbl = ms["label"]
            gap_counts[lbl] = gap_counts.get(lbl, 0) + 1
    skill_gaps = [
        {"skill": lbl, "recommended_by_count": cnt}
        for lbl, cnt in sorted(gap_counts.items(), key=lambda x: (-x[1], x[0]))[:15]
    ]

    snapshot = {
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
        "identified_skill_gaps": skill_gaps,
        "scope_disclaimer": (
            "Category predictions come from a classifier trained on Kaggle Resume.csv (24 broad categories). "
            "Occupation recommendations are ranked strictly by IDF-weighted overlap of extracted ESCO skills "
            "against ESCO essential (75%) and optional (25%) skill lists — NOT a supervised job-matching model."
        ),
    }

    # Persist in resume_analyses table for history & restart durability!
    rec = ResumeAnalysis(
        user_id=current_user.id,
        resume_id=resume.id,
        predicted_category=predicted_cat,
        confidence=classification.get("confidence") if classification.get("available") else None,
        top_predictions=classification.get("top_predictions", []),
        extracted_skills=resume.extracted_skills or [],
        esco_skills=esco_skills,
        education_details=resume.extracted_education or [],
        experience_details=resume.extracted_experience or [],
        recommended_occupations=occupations,
        identified_skill_gaps=skill_gaps,
        analysis_results=snapshot,
        model_version=classification.get("model_algorithm"),
    )
    db.add(rec)
    log_activity(
        db,
        current_user.id,
        "resume_analysis",
        f"Analyzed resume '{resume.filename}' → predicted {predicted_cat or 'N/A'} ({len(esco_skills)} ESCO skills)",
    )
    db.commit()
    db.refresh(rec)

    snapshot["analysis_id"] = rec.id
    snapshot["created_at"] = rec.created_at.isoformat()
    return snapshot


@router.get("/status")
def intelligence_status():
    return get_pipeline_status()


@router.get("/model-metrics")
def model_metrics(current_user: User = Depends(get_current_user)):
    report = get_full_evaluation_report()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation metrics report not found.")
    return report


@router.post("/classify")
def classify_resume_endpoint(
    payload: ClassifyTextRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = payload.text or ""
    if payload.resume_id is not None:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        text = resume.raw_text
    if not text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide a valid resume_id or text.")
    return classify_resume(text, top_k=payload.top_k)


@router.post("/analyze-resume/{resume_id}")
def full_resume_intelligence(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return run_and_persist_resume_analysis(resume_id, current_user, db)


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
def esco_occupation_detail(occ_id: str, current_user: User = Depends(get_current_user)):
    detail = get_esco_occupation_detail(occ_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ESCO occupation not found.")
    return detail


@router.get("/esco/categories")
def esco_categories(current_user: User = Depends(get_current_user)):
    mappings = get_category_mappings()
    return {"count": len(mappings), "mappings": mappings}


# ---------------------------------------------------------------------------
# Persistent AI Resume Analyses CRUD (/api/analyses)
# ---------------------------------------------------------------------------

@analyses_router.get("")
def list_resume_analyses(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ResumeAnalysis)
        .options(joinedload(ResumeAnalysis.resume))
        .filter(ResumeAnalysis.user_id == current_user.id)
        .order_by(ResumeAnalysis.created_at.desc())
        .all()
    )
    return [
        {
            "id": a.id,
            "resume_id": a.resume_id,
            "resume_filename": a.resume.filename if a.resume else "Deleted Resume",
            "predicted_category": a.predicted_category,
            "confidence": a.confidence,
            "confidence_pct": round((a.confidence or 0) * 100, 1) if a.confidence is not None else None,
            "curated_skills_count": len(a.extracted_skills or []),
            "esco_skills_count": len(a.esco_skills or []),
            "occupations_count": len(a.recommended_occupations or []),
            "skill_gaps_count": len(a.identified_skill_gaps or []),
            "model_version": a.model_version,
            "created_at": a.created_at,
        }
        for a in rows
    ]


@analyses_router.get("/{analysis_id}")
def get_resume_analysis_detail(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.id == analysis_id, ResumeAnalysis.user_id == current_user.id)
        .first()
    )
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume analysis not found.")
    data = dict(a.analysis_results or {})
    data["analysis_id"] = a.id
    data["created_at"] = a.created_at.isoformat()
    return data


@analyses_router.delete("/{analysis_id}", response_model=MessageResponse)
def delete_resume_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.id == analysis_id, ResumeAnalysis.user_id == current_user.id)
        .first()
    )
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume analysis not found.")
    db.delete(a)
    log_activity(db, current_user.id, "delete_analysis", f"Deleted AI resume analysis #{analysis_id}")
    db.commit()
    return MessageResponse(message="Resume analysis deleted.")
