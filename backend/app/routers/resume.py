import uuid
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    get_current_user,
    log_activity,
    safe_resolve_upload_path,
    sanitize_filename,
    sha256_bytes,
)
from app.database import get_db
from app.models import Resume, User
from app.schemas import MessageResponse, ResumeDetail, ResumeSummary
from app.utils.resume_processor import extract_text_from_bytes, parse_resume_bytes, parse_resume_text

router = APIRouter(prefix="/resume", tags=["Resumes"])
resumes_alias_router = APIRouter(prefix="/resumes", tags=["Resumes (REST)"])


def _do_upload(file: UploadFile, data: bytes, current_user: User, db: Session) -> dict:
    display_name = sanitize_filename(file.filename or "resume")
    content_hash = sha256_bytes(data)

    # Check if user already uploaded identical content (informational duplicate warning, still allowed or flagged)
    existing_dup = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id, Resume.content_hash == content_hash)
        .first()
    )

    try:
        ext, parsed = parse_resume_bytes(
            data=data,
            filename=display_name,
            content_type=file.content_type or "",
            max_bytes=settings.max_upload_bytes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    stored_name = f"{current_user.id}_{uuid.uuid4().hex}{ext}"
    dest = safe_resolve_upload_path(stored_name)
    dest.write_bytes(data)

    resume = Resume(
        user_id=current_user.id,
        filename=display_name,
        stored_filename=stored_name,
        file_type=ext.lstrip(".").upper(),
        file_size=len(data),
        file_path=str(dest),
        content_hash=content_hash,
        processing_status="completed",
        raw_text=parsed["raw_text"],
        personal_information=parsed["personal_information"],
        extracted_skills=parsed["skills"],
        extracted_education=parsed["education"],
        extracted_experience=parsed["experience"],
        extracted_projects=parsed["projects"],
        extracted_certifications=parsed["certifications"],
    )
    db.add(resume)
    log_activity(db, current_user.id, "resume_upload", f"Uploaded resume: {display_name} ({len(parsed['skills'])} skills extracted)")
    db.commit()
    db.refresh(resume)

    out = ResumeDetail.model_validate(resume).model_dump()
    if existing_dup:
        out["duplicate_warning"] = (
            f"Note: An identical file was previously uploaded as '{existing_dup.filename}' "
            f"on {existing_dup.created_at.strftime('%Y-%m-%d')}."
        )
    return out


@router.post("/upload", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _do_upload(file, await file.read(), current_user, db)


@router.get("/", response_model=List[ResumeSummary])
def list_resumes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )


@router.get("/{resume_id}", response_model=ResumeDetail)
def get_resume(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return resume


@router.get("/{resume_id}/download")
def download_resume_file(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    file_path = safe_resolve_upload_path(resume.stored_filename)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored resume file not found.")
    return FileResponse(file_path, filename=resume.filename)


@router.delete("/{resume_id}", response_model=MessageResponse)
def delete_resume(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    try:
        file_path = safe_resolve_upload_path(resume.stored_filename)
        if file_path.exists():
            file_path.unlink()
    except Exception:
        pass

    fname = resume.filename
    db.delete(resume)
    log_activity(db, current_user.id, "resume_delete", f"Deleted resume: {fname}")
    db.commit()
    return MessageResponse(message="Resume deleted successfully.")


@router.post("/{resume_id}/reprocess", response_model=ResumeDetail)
def reprocess_resume(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    file_path = safe_resolve_upload_path(resume.stored_filename)
    if file_path.exists():
        ext = f".{resume.file_type.lower()}"
        raw_text = extract_text_from_bytes(file_path.read_bytes(), ext)
        parsed = parse_resume_text(raw_text)
    else:
        parsed = parse_resume_text(resume.raw_text)

    resume.raw_text = parsed["raw_text"]
    resume.personal_information = parsed["personal_information"]
    resume.extracted_skills = parsed["skills"]
    resume.extracted_education = parsed["education"]
    resume.extracted_experience = parsed["experience"]
    resume.extracted_projects = parsed["projects"]
    resume.extracted_certifications = parsed["certifications"]
    resume.processing_status = "completed"
    log_activity(db, current_user.id, "resume_reprocess", f"Reprocessed resume: {resume.filename}")
    db.commit()
    db.refresh(resume)
    return resume


# RESTful plural aliases (/api/resumes/*)
@resumes_alias_router.post("/upload", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED)
async def alias_upload(file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _do_upload(file, await file.read(), current_user, db)


@resumes_alias_router.get("", response_model=List[ResumeSummary])
def alias_list(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list_resumes(current_user, db)


@resumes_alias_router.get("/{resume_id}", response_model=ResumeDetail)
def alias_get(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_resume(resume_id, current_user, db)


@resumes_alias_router.get("/{resume_id}/download")
def alias_download(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return download_resume_file(resume_id, current_user, db)


@resumes_alias_router.delete("/{resume_id}", response_model=MessageResponse)
def alias_delete(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return delete_resume(resume_id, current_user, db)
