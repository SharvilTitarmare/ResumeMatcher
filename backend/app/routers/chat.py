from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database import get_db
from app.models import Analysis, ChatMessage, Resume, User
from app.schemas import ChatMessageOut, ChatMessageRequest, ChatResponse, MessageResponse
from app.utils.career_advisor import generate_advisor_reply, get_llm_provider_status
from app.utils.similarity_scorer import categorize_score

router = APIRouter(prefix="/chat", tags=["Career Advisor"])


def _build_user_context(user: User, db: Session) -> dict:
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )
    all_skills = sorted({
        s["name"]
        for r in resumes
        for s in (r.extracted_skills or [])
        if isinstance(s, dict) and s.get("name")
    })

    latest_analysis = (
        db.query(Analysis)
        .options(joinedload(Analysis.job_description))
        .filter(Analysis.user_id == user.id)
        .order_by(Analysis.created_at.desc())
        .first()
    )

    latest_ctx = None
    if latest_analysis:
        latest_ctx = {
            "job_title": latest_analysis.job_description.job_title if latest_analysis.job_description else "",
            "company_name": latest_analysis.job_description.company_name if latest_analysis.job_description else "",
            "overall_score": latest_analysis.overall_score,
            "category": categorize_score(latest_analysis.overall_score),
            "ats_score": latest_analysis.ats_score,
            "tfidf_score": latest_analysis.tfidf_score,
            "keyword_score": latest_analysis.keyword_score,
            "semantic_score": latest_analysis.semantic_score,
            "semantic_available": latest_analysis.semantic_available,
            "skill_score": latest_analysis.skill_score,
            "experience_score": latest_analysis.experience_score,
            "experience_available": latest_analysis.experience_available,
            "matched_skills": [s["name"] for s in (latest_analysis.matched_skills or [])],
            "missing_skills": [s["name"] for s in (latest_analysis.missing_skills or [])],
            "ats_feedback_items": (latest_analysis.ats_feedback or {}).get("feedback", []),
        }

    return {"skills": all_skills, "latest_analysis": latest_ctx}


@router.get("/status")
def advisor_status(current_user: User = Depends(get_current_user)):
    return get_llm_provider_status()


@router.post("/message", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
def send_chat_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = payload.message.strip()
    user_msg = ChatMessage(
        user_id=current_user.id,
        role="user",
        message=text,
        source_type="user",
    )
    db.add(user_msg)
    db.flush()

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id, ChatMessage.id != user_msg.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(12)
        .all()
    )
    history = [{"role": m.role, "message": m.message} for m in reversed(history_rows)]
    context = _build_user_context(current_user, db)

    reply_text, source_type = generate_advisor_reply(text, context, history)
    assistant_msg = ChatMessage(
        user_id=current_user.id,
        role="assistant",
        message=reply_text,
        source_type=source_type,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return ChatResponse(
        user_message=user_msg,
        assistant_message=assistant_msg,
        provider_status=get_llm_provider_status(),
    )


@router.get("/history", response_model=List[ChatMessageOut])
def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


@router.delete("/history", response_model=MessageResponse)
def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id).delete()
    db.commit()
    return MessageResponse(message="Chat history cleared successfully.")
