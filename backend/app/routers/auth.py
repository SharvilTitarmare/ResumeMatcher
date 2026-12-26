import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    REMEMBER_EXPIRE_MINUTES,
    auth_rate_limiter,
    clear_session_cookie,
    create_access_token,
    generate_reset_token,
    get_current_user,
    hash_password,
    hash_reset_token,
    log_activity,
    set_session_cookie,
    verify_password,
)
from app.database import get_db
from app.models import User, UserPreferences, UserProfile
from app.schemas import (
    AuthResponse,
    ForgotPasswordRequest,
    MessageResponse,
    PasswordChangeRequest,
    ResetPasswordRequest,
    UserLogin,
    UserOut,
    UserProfileUpdate,
    UserRegister,
    UserSettingsUpdate,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _derive_names(payload: UserRegister) -> tuple[str, str]:
    if payload.full_name and payload.full_name.strip():
        parts = payload.full_name.strip().split(None, 1)
        return parts[0], (parts[1] if len(parts) > 1 else "")
    first = (payload.first_name or "").strip()
    last = (payload.last_name or "").strip()
    if not first:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Full name or first name is required.",
        )
    return first, last


def _generate_unique_username(email: str, db: Session) -> str:
    base = re.sub(r"[^A-Za-z0-9_.-]+", "_", email.split("@")[0]).strip("_.-") or "user"
    base = base[:50]
    if not db.query(User).filter(User.username == base).first():
        return base
    for _ in range(10):
        candidate = f"{base}_{secrets.token_hex(2)}"
        if not db.query(User).filter(User.username == candidate).first():
            return candidate
    return f"user_{secrets.token_hex(4)}"


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, request: Request, response: Response, db: Session = Depends(get_db)):
    auth_rate_limiter.check(request, bucket="register")

    if payload.password != payload.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password and confirmation password do not match.",
        )

    if payload.terms_accepted is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must accept the terms and conditions to register.",
        )

    first_name, last_name = _derive_names(payload)
    email_lower = payload.email.lower()
    username = payload.username.strip() if payload.username else _generate_unique_username(email_lower, db)

    existing = (
        db.query(User)
        .filter(or_(User.email == email_lower, User.username == username))
        .first()
    )
    if existing:
        if existing.email == email_lower:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This username is already taken.",
        )

    now = datetime.now(timezone.utc)
    user = User(
        first_name=first_name,
        last_name=last_name,
        username=username,
        email=email_lower,
        hashed_password=hash_password(payload.password),
        is_active=True,
        onboarding_completed=False,
        terms_accepted_at=now,
        last_login=now,
    )
    db.add(user)
    db.flush()

    # Initialize linked profile & preferences rows automatically
    db.add(UserProfile(user_id=user.id))
    db.add(UserPreferences(user_id=user.id))
    log_activity(db, user.id, "register", f"Created SkillMatch AI account ({email_lower})")

    db.commit()
    db.refresh(user)

    token, expires_in = create_access_token(user.id, user.username)
    set_session_cookie(response, token, max_age=expires_in)
    return AuthResponse(access_token=token, expires_in=expires_in, user=user)


@router.post("/login", response_model=AuthResponse)
def login(payload: UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    auth_rate_limiter.check(request, bucket="login")

    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive.",
        )

    user.last_login = datetime.now(timezone.utc)
    log_activity(db, user.id, "login", "Signed in to SkillMatch AI")
    db.commit()
    db.refresh(user)

    mins = REMEMBER_EXPIRE_MINUTES if payload.remember_me else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    token, expires_in = create_access_token(user.id, user.username, expires_minutes=mins)
    set_session_cookie(response, token, max_age=expires_in)
    return AuthResponse(access_token=token, expires_in=expires_in, user=user)


@router.post("/logout", response_model=MessageResponse)
def logout(
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    clear_session_cookie(response)
    log_activity(db, current_user.id, "logout", "Signed out of SkillMatch AI")
    db.commit()
    return MessageResponse(message="Signed out successfully.")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/profile", response_model=UserOut)
def update_profile_legacy(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.email is not None and payload.email.lower() != current_user.email:
        conflict = db.query(User).filter(User.email == payload.email.lower(), User.id != current_user.id).first()
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already in use.")
        current_user.email = payload.email.lower()

    if payload.username is not None and payload.username != current_user.username:
        conflict = db.query(User).filter(User.username == payload.username, User.id != current_user.id).first()
        if conflict:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken.")
        current_user.username = payload.username

    if payload.full_name is not None and payload.full_name.strip():
        parts = payload.full_name.strip().split(None, 1)
        current_user.first_name = parts[0]
        current_user.last_name = parts[1] if len(parts) > 1 else ""
    else:
        if payload.first_name is not None:
            current_user.first_name = payload.first_name.strip()
        if payload.last_name is not None:
            current_user.last_name = payload.last_name.strip()

    log_activity(db, current_user.id, "profile_update", "Updated basic account details")
    db.commit()
    db.refresh(current_user)
    return current_user


@router.put("/settings", response_model=UserOut)
def update_settings(
    payload: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.email_notifications is not None:
        current_user.email_notifications = payload.email_notifications
    if payload.learning_preferences is not None:
        current_user.learning_preferences = payload.learning_preferences.model_dump()
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New passwords do not match.")
    current_user.hashed_password = hash_password(payload.new_password)
    log_activity(db, current_user.id, "password_change", "Updated account password")
    db.commit()
    return MessageResponse(message="Password updated successfully.")


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    auth_rate_limiter.check(request, bucket="forgot")

    user = db.query(User).filter(User.email == payload.email.lower()).first()
    response = {
        "message": (
            "If an account with that email exists, a local password reset token has been generated. "
            "No email was sent because no external email service is configured."
        )
    }
    if user:
        raw_token, token_hash = generate_reset_token()
        user.reset_token_hash = token_hash
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES
        )
        log_activity(db, user.id, "password_reset_request", "Requested local password reset token")
        db.commit()
        if settings.APP_ENV in ("development", "testing"):
            response["dev_reset_token"] = raw_token
            response["expires_in_minutes"] = settings.PASSWORD_RESET_EXPIRE_MINUTES
            response["note"] = (
                "Local development mode (no paid email provider configured): "
                "use dev_reset_token on the Reset Password page."
            )
    return response


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    auth_rate_limiter.check(request, bucket="reset")

    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Passwords do not match.")

    token_hash = hash_reset_token(payload.token.strip())
    user = db.query(User).filter(User.reset_token_hash == token_hash).first()
    if not user or not user.reset_token_expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    exp = user.reset_token_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > exp:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user.hashed_password = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    log_activity(db, user.id, "password_reset", "Completed password reset")
    db.commit()
    return MessageResponse(message="Password has been reset successfully. You can now sign in.")
