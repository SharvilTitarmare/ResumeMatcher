from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.security import (
    clear_session_cookie,
    get_current_user,
    hash_password,
    log_activity,
    safe_resolve_avatar_path,
    safe_resolve_upload_path,
    verify_password,
)
from app.database import get_db
from app.models import Resume, User
from app.schemas import AccountDeleteRequest, EmailChangeRequest, MessageResponse, PasswordChangeRequest, UserOut

router = APIRouter(prefix="/account", tags=["Account Management"])


@router.put("/password", response_model=MessageResponse)
def update_account_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New passwords do not match.")
    current_user.hashed_password = hash_password(payload.new_password)
    log_activity(db, current_user.id, "password_change", "Changed account password")
    db.commit()
    return MessageResponse(message="Password updated successfully.")


@router.put("/email", response_model=UserOut)
def update_account_email(
    payload: EmailChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    new_email = payload.new_email.lower()
    if new_email == current_user.email:
        return current_user
    conflict = db.query(User).filter(User.email == new_email, User.id != current_user.id).first()
    if conflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This email address is already in use.")
    current_user.email = new_email
    log_activity(db, current_user.id, "email_change", f"Changed account email to {new_email}")
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("", response_model=MessageResponse)
def delete_account(
    payload: AccountDeleteRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.confirm_text.strip().upper() != "DELETE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please type DELETE to confirm permanent account deletion.",
        )
    if not verify_password(payload.password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password verification failed.")

    # Delete all private uploaded resume files & avatar from disk before cascading DB deletion
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    for r in resumes:
        try:
            fp = safe_resolve_upload_path(r.stored_filename)
            if fp.exists():
                fp.unlink()
        except Exception:
            pass

    if current_user.profile_picture:
        try:
            ap = safe_resolve_avatar_path(current_user.profile_picture)
            if ap.exists():
                ap.unlink()
        except Exception:
            pass

    db.delete(current_user)
    db.commit()
    clear_session_cookie(response)
    return MessageResponse(message="Account and all associated data permanently deleted.")
