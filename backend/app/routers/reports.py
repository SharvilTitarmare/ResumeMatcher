from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database import get_db
from app.models import Analysis, User
from app.utils.report_generator import generate_analysis_pdf
from app.utils.similarity_scorer import categorize_score

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/{analysis_id}/pdf")
def download_analysis_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis)
        .options(
            joinedload(Analysis.job_description),
            joinedload(Analysis.resume),
            joinedload(Analysis.recommendations),
        )
        .filter(Analysis.id == analysis_id, Analysis.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    data = {
        "candidate_name": f"{current_user.first_name} {current_user.last_name}".strip() or current_user.username,
        "resume_filename": analysis.resume.filename if analysis.resume else "Resume",
        "job_description": {
            "job_title": analysis.job_description.job_title if analysis.job_description else "",
            "company_name": analysis.job_description.company_name if analysis.job_description else "",
        },
        "created_at": analysis.created_at.isoformat(),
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
        "matched_skills": analysis.matched_skills or [],
        "missing_skills": analysis.missing_skills or [],
        "additional_skills": analysis.additional_skills or [],
        "ats_score": analysis.ats_score,
        "ats_feedback": analysis.ats_feedback or {},
    }
    recs = [
        {
            "skill_name": r.skill_name,
            "course_title": r.course_title,
            "provider": r.provider,
            "phase": r.phase,
        }
        for r in analysis.recommendations
    ]
    pdf_bytes = generate_analysis_pdf(data, recs)
    filename = f"SkillMatch_Report_{analysis.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
