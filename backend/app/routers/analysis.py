from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database import get_db
from app.models import Analysis, JobDescription, Recommendation, Resume, User
from app.schemas import AnalysisDetail, AnalysisSummary, AnalyzeRequest, MessageResponse
from app.utils.ats_analyzer import analyze_ats
from app.utils.course_recommender import generate_skill_resources
from app.utils.education_analyzer import analyze_education
from app.utils.experience_analyzer import analyze_experience
from app.utils.keyword_analyzer import analyze_keywords
from app.utils.resume_processor import detect_sections
from app.utils.similarity_scorer import (
    categorize_score,
    compute_semantic_similarity,
    compute_tfidf_similarity,
    compute_weighted_overall_score,
)
from app.utils.skill_extractor import compare_skills, extract_skills

router = APIRouter(prefix="/analysis", tags=["Analysis"])


def serialize_analysis_detail(analysis: Analysis) -> dict:
    recs = [
        {
            "id": r.id,
            "skill_name": r.skill_name,
            "category": r.category,
            "course_title": r.course_title,
            "provider": r.provider,
            "course_url": r.course_url,
            "resource_type": r.resource_type,
            "description": r.description,
            "verified_price": r.verified_price,
            "verified_duration": r.verified_duration,
            "verified_rating": r.verified_rating,
            "relevance_score": r.relevance_score,
            "phase": r.phase,
            "progress": (
                {
                    "id": r.progress.id,
                    "status": r.progress.status,
                    "progress_percentage": r.progress.progress_percentage,
                }
                if r.progress
                else None
            ),
        }
        for r in analysis.recommendations
    ]
    return {
        "id": analysis.id,
        "user_id": analysis.user_id,
        "resume_id": analysis.resume_id,
        "resume_filename": analysis.resume.filename if analysis.resume else None,
        "job_description": analysis.job_description,
        "overall_score": analysis.overall_score,
        "compatibility_category": categorize_score(analysis.overall_score),
        "tfidf_score": analysis.tfidf_score,
        "keyword_score": analysis.keyword_score,
        "semantic_score": analysis.semantic_score,
        "semantic_available": analysis.semantic_available,
        "semantic_model": analysis.semantic_model,
        "skill_score": analysis.skill_score,
        "experience_score": analysis.experience_score,
        "experience_available": analysis.experience_available,
        "education_score": analysis.education_score,
        "education_available": analysis.education_available,
        "weights_used": analysis.weights_used,
        "scoring_note": analysis.scoring_note,
        "matched_skills": analysis.matched_skills,
        "missing_skills": analysis.missing_skills,
        "additional_skills": analysis.additional_skills,
        "keyword_details": analysis.keyword_details,
        "experience_details": analysis.experience_details,
        "education_details": analysis.education_details,
        "ats_score": analysis.ats_score,
        "ats_feedback": analysis.ats_feedback,
        "recommendations": recs,
        "created_at": analysis.created_at,
    }


@router.post("/analyze", response_model=AnalysisDetail, status_code=status.HTTP_201_CREATED)
def analyze_resume(
    payload: AnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected resume not found.")

    combined_jd_text = "\n".join(
        p for p in [payload.job_title, payload.description, payload.additional_requirements or ""] if p
    )

    # 1. Extract JD skills & compare with resume skills
    job_skills = extract_skills(combined_jd_text)
    resume_skills = resume.extracted_skills or extract_skills(resume.raw_text)
    skill_result = compare_skills(resume_skills, job_skills)

    # 2. Save JobDescription record
    jd = JobDescription(
        user_id=current_user.id,
        job_title=payload.job_title.strip(),
        company_name=(payload.company_name or "").strip(),
        description=payload.description.strip(),
        required_skills=job_skills,
        required_experience=(payload.required_experience or "").strip(),
        required_education=(payload.required_education or "").strip(),
        additional_requirements=(payload.additional_requirements or "").strip(),
    )
    db.add(jd)
    db.flush()

    # 3. Similarity components
    tfidf_score = compute_tfidf_similarity(resume.raw_text, combined_jd_text)
    keyword_result = analyze_keywords(resume.raw_text, combined_jd_text, top_n=25)
    semantic_result = compute_semantic_similarity(resume.raw_text, combined_jd_text)

    # 4. Experience & Education comparison
    experience_result = analyze_experience(
        experience_entries=resume.extracted_experience or [],
        resume_text=resume.raw_text,
        explicit_requirement=payload.required_experience or "",
        job_text=combined_jd_text,
    )
    education_result = analyze_education(
        education_entries=resume.extracted_education or [],
        resume_text=resume.raw_text,
        explicit_requirement=payload.required_education or "",
        job_text=combined_jd_text,
    )

    # 5. Weighted overall score
    weighted = compute_weighted_overall_score(
        tfidf_score=tfidf_score,
        keyword_score=keyword_result["keyword_score"],
        semantic_score=semantic_result["score"] if semantic_result["available"] else None,
        skill_score=skill_result["skill_score"],
        experience_score=experience_result["experience_score"] if experience_result["experience_available"] else None,
    )

    # 6. Heuristic ATS analysis
    sections = sorted([k for k, v in detect_sections(resume.raw_text).items() if k != "header" and v])
    ats_result = analyze_ats(
        resume_text=resume.raw_text,
        personal_info=resume.personal_information or {},
        sections_detected=sections,
        missing_skills=skill_result["missing_skills"],
        keyword_details=keyword_result,
    )

    analysis = Analysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=jd.id,
        overall_score=weighted["overall_score"],
        tfidf_score=tfidf_score,
        keyword_score=keyword_result["keyword_score"],
        semantic_score=semantic_result["score"] if semantic_result["available"] else None,
        semantic_available=bool(semantic_result["available"]),
        semantic_model=semantic_result["model_name"],
        skill_score=skill_result["skill_score"],
        experience_score=experience_result["experience_score"] if experience_result["experience_available"] else None,
        experience_available=bool(experience_result["experience_available"]),
        education_score=education_result["education_score"] if education_result["education_available"] else None,
        education_available=bool(education_result["education_available"]),
        weights_used=weighted["weights_used"],
        scoring_note=weighted["scoring_note"],
        matched_skills=skill_result["matched_skills"],
        missing_skills=skill_result["missing_skills"],
        additional_skills=skill_result["additional_skills"],
        keyword_details=keyword_result,
        experience_details=experience_result,
        education_details=education_result,
        ats_score=ats_result["ats_score"],
        ats_feedback=ats_result,
    )
    db.add(analysis)
    db.flush()

    # 7. Auto-generate learning recommendations for missing skills (up to top 10 missing skills, 3 resources each)
    preferred_providers = (current_user.learning_preferences or {}).get("preferred_providers", [])
    for skill in skill_result["missing_skills"][:10]:
        resources = generate_skill_resources(skill["name"], preferred_providers=preferred_providers)[:3]
        for res in resources:
            db.add(
                Recommendation(
                    user_id=current_user.id,
                    analysis_id=analysis.id,
                    skill_name=res["skill_name"],
                    category=res["category"],
                    course_title=res["course_title"],
                    provider=res["provider"],
                    course_url=res["course_url"],
                    resource_type=res["resource_type"],
                    description=res["description"],
                    verified_price=res["verified_price"],
                    verified_duration=res["verified_duration"],
                    verified_rating=res["verified_rating"],
                    relevance_score=res["relevance_score"],
                    phase=res["phase"],
                )
            )

    db.commit()
    loaded = (
        db.query(Analysis)
        .options(
            joinedload(Analysis.job_description),
            joinedload(Analysis.resume),
            joinedload(Analysis.recommendations).joinedload(Recommendation.progress),
        )
        .filter(Analysis.id == analysis.id)
        .first()
    )
    return serialize_analysis_detail(loaded)


@router.get("/", response_model=List[AnalysisSummary])
def list_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Analysis)
        .options(joinedload(Analysis.job_description), joinedload(Analysis.resume))
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .all()
    )
    return [
        AnalysisSummary(
            id=a.id,
            resume_id=a.resume_id,
            resume_filename=a.resume.filename if a.resume else None,
            job_title=a.job_description.job_title if a.job_description else "",
            company_name=a.job_description.company_name if a.job_description else "",
            overall_score=a.overall_score,
            ats_score=a.ats_score,
            matched_count=len(a.matched_skills or []),
            missing_count=len(a.missing_skills or []),
            semantic_available=a.semantic_available,
            experience_available=a.experience_available,
            education_available=a.education_available,
            created_at=a.created_at,
        )
        for a in rows
    ]


@router.get("/{analysis_id}", response_model=AnalysisDetail)
def get_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis)
        .options(
            joinedload(Analysis.job_description),
            joinedload(Analysis.resume),
            joinedload(Analysis.recommendations).joinedload(Recommendation.progress),
        )
        .filter(Analysis.id == analysis_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return serialize_analysis_detail(analysis)


@router.delete("/{analysis_id}", response_model=MessageResponse)
def delete_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis)
        .filter(Analysis.id == analysis_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    db.delete(analysis)
    db.commit()
    return MessageResponse(message="Analysis deleted successfully.")
