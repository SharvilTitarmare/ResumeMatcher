import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.security import (
    get_current_user,
    log_activity,
    safe_resolve_avatar_path,
    validate_image_magic_bytes,
)
from app.database import get_db
from app.models import (
    ActivityHistory,
    Analysis,
    Resume,
    ResumeAnalysis,
    SavedOccupation,
    User,
    UserPreferences,
    UserProfile,
)
from app.schemas import ActivityOut, FullProfileUpdate, OnboardingRequest, PreferencesUpdate

router = APIRouter(prefix="/profile", tags=["Profile & Personalization"])

ALLOWED_AVATAR_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_AVATAR_BYTES = 3 * 1024 * 1024  # 3 MB


def ensure_profile(db: Session, user: User) -> UserProfile:
    prof = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not prof:
        prof = UserProfile(user_id=user.id)
        db.add(prof)
        db.flush()
    return prof


def ensure_preferences(db: Session, user: User) -> UserPreferences:
    prefs = db.query(UserPreferences).filter(UserPreferences.user_id == user.id).first()
    if not prefs:
        prefs = UserPreferences(user_id=user.id)
        db.add(prefs)
        db.flush()
    return prefs


def compute_profile_completion(user: User, profile: UserProfile) -> dict:
    checks = [
        ("Full Name", bool(user.full_name)),
        ("Phone", bool(profile.phone)),
        ("Location", bool(profile.location)),
        ("Professional Summary", bool(profile.professional_summary)),
        ("Education", bool(profile.education or profile.degree)),
        ("College / University", bool(profile.college)),
        ("Graduation Year", bool(profile.graduation_year)),
        ("Experience Level", bool(profile.experience_level)),
        ("Technical Skills", bool(profile.technical_skills)),
        ("Preferred Job Roles", bool(profile.preferred_roles)),
        ("Career Interests", bool(profile.career_interests)),
        ("LinkedIn / GitHub / Portfolio", bool(profile.linkedin_url or profile.github_url or profile.portfolio_url)),
    ]
    done = sum(1 for _, ok in checks if ok)
    missing = [label for label, ok in checks if not ok]
    return {
        "percentage": round((done / len(checks)) * 100),
        "completed_fields": done,
        "total_fields": len(checks),
        "missing_fields": missing,
    }


def serialize_profile_bundle(user: User, profile: UserProfile, prefs: UserPreferences) -> dict:
    return {
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "full_name": user.full_name,
            "username": user.username,
            "email": user.email,
            "profile_picture": user.profile_picture,
            "onboarding_completed": bool(user.onboarding_completed),
            "last_login": user.last_login,
            "created_at": user.created_at,
        },
        "profile": {
            "phone": profile.phone or "",
            "location": profile.location or "",
            "professional_summary": profile.professional_summary or "",
            "education": profile.education or "",
            "college": profile.college or "",
            "degree": profile.degree or "",
            "specialization": profile.specialization or "",
            "graduation_year": profile.graduation_year,
            "experience_level": profile.experience_level or "",
            "technical_skills": profile.technical_skills or [],
            "preferred_roles": profile.preferred_roles or [],
            "career_interests": profile.career_interests or [],
            "linkedin_url": profile.linkedin_url or "",
            "github_url": profile.github_url or "",
            "portfolio_url": profile.portfolio_url or "",
            "updated_at": profile.updated_at,
        },
        "preferences": {
            "preferred_job_roles": prefs.preferred_job_roles or [],
            "preferred_locations": prefs.preferred_locations or [],
            "preferred_work_mode": prefs.preferred_work_mode or "hybrid",
            "career_interests": prefs.career_interests or [],
            "notification_preferences": prefs.notification_preferences or {},
            "updated_at": prefs.updated_at,
        },
        "profile_completion": compute_profile_completion(user, profile),
    }


def _apply_profile_fields(user: User, profile: UserProfile, payload: FullProfileUpdate) -> None:
    if payload.full_name is not None and payload.full_name.strip():
        parts = payload.full_name.strip().split(None, 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
    else:
        if payload.first_name is not None:
            user.first_name = payload.first_name.strip()
        if payload.last_name is not None:
            user.last_name = payload.last_name.strip()

    scalar_fields = [
        "phone", "location", "professional_summary", "education", "college",
        "degree", "specialization", "graduation_year", "experience_level",
        "linkedin_url", "github_url", "portfolio_url",
    ]
    for f in scalar_fields:
        val = getattr(payload, f)
        if val is not None:
            setattr(profile, f, val.strip() if isinstance(val, str) else val)

    for lf in ("technical_skills", "preferred_roles", "career_interests"):
        val = getattr(payload, lf)
        if val is not None:
            # Deduplicate case-insensitively while preserving order
            seen = set()
            cleaned = []
            for item in val:
                s = str(item).strip()
                if s and s.lower() not in seen:
                    seen.add(s.lower())
                    cleaned.append(s)
            setattr(profile, lf, cleaned)


@router.get("")
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ensure_profile(db, current_user)
    prefs = ensure_preferences(db, current_user)
    db.commit()
    return serialize_profile_bundle(current_user, profile, prefs)


@router.put("")
def update_full_profile(
    payload: FullProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = ensure_profile(db, current_user)
    prefs = ensure_preferences(db, current_user)
    _apply_profile_fields(current_user, profile, payload)
    # Keep preferences aligned if user updates preferred roles / interests
    if payload.preferred_roles is not None and not prefs.preferred_job_roles:
        prefs.preferred_job_roles = profile.preferred_roles
    if payload.career_interests is not None and not prefs.career_interests:
        prefs.career_interests = profile.career_interests

    log_activity(db, current_user.id, "profile_update", "Updated profile information")
    db.commit()
    db.refresh(current_user)
    db.refresh(profile)
    db.refresh(prefs)
    return serialize_profile_bundle(current_user, profile, prefs)


@router.post("/onboarding")
def complete_onboarding(
    payload: OnboardingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = ensure_profile(db, current_user)
    prefs = ensure_preferences(db, current_user)

    if not payload.skipped:
        _apply_profile_fields(current_user, profile, payload)
        if payload.preferred_roles is not None:
            prefs.preferred_job_roles = profile.preferred_roles
        if payload.career_interests is not None:
            prefs.career_interests = profile.career_interests
        if payload.preferred_locations is not None:
            prefs.preferred_locations = [l.strip() for l in payload.preferred_locations if l.strip()]
        if payload.preferred_work_mode is not None:
            prefs.preferred_work_mode = payload.preferred_work_mode
        log_activity(db, current_user.id, "onboarding", "Completed profile onboarding")
    else:
        log_activity(db, current_user.id, "onboarding", "Skipped initial profile onboarding")

    current_user.onboarding_completed = True
    db.commit()
    db.refresh(current_user)
    db.refresh(profile)
    db.refresh(prefs)
    return serialize_profile_bundle(current_user, profile, prefs)


@router.put("/preferences")
def update_preferences(
    payload: PreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = ensure_profile(db, current_user)
    prefs = ensure_preferences(db, current_user)

    if payload.preferred_job_roles is not None:
        cleaned = [r.strip() for r in payload.preferred_job_roles if str(r).strip()]
        prefs.preferred_job_roles = cleaned
        profile.preferred_roles = cleaned
    if payload.preferred_locations is not None:
        prefs.preferred_locations = [l.strip() for l in payload.preferred_locations if str(l).strip()]
    if payload.preferred_work_mode is not None:
        prefs.preferred_work_mode = payload.preferred_work_mode
    if payload.career_interests is not None:
        cleaned_ci = [c.strip() for c in payload.career_interests if str(c).strip()]
        prefs.career_interests = cleaned_ci
        profile.career_interests = cleaned_ci
    if payload.notification_preferences is not None:
        prefs.notification_preferences = payload.notification_preferences

    log_activity(db, current_user.id, "preferences_update", "Updated career and notification preferences")
    db.commit()
    db.refresh(prefs)
    db.refresh(profile)
    return serialize_profile_bundle(current_user, profile, prefs)


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_AVATAR_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed: PNG, JPG, JPEG, WEBP.",
        )
    data = await file.read()
    if not data or len(data) > MAX_AVATAR_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image must be non-empty and under 3 MB.",
        )
    if not validate_image_magic_bytes(data, ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is not a valid image.",
        )

    # Delete previous avatar file if any
    if current_user.profile_picture:
        try:
            old = safe_resolve_avatar_path(current_user.profile_picture)
            if old.exists():
                old.unlink()
        except Exception:
            pass

    stored_name = f"avatar_{current_user.id}_{uuid.uuid4().hex[:10]}{ext}"
    dest = safe_resolve_avatar_path(stored_name)
    dest.write_bytes(data)
    current_user.profile_picture = stored_name
    log_activity(db, current_user.id, "avatar_update", "Updated profile picture")
    db.commit()
    return {"profile_picture": stored_name, "url": f"/api/profile/avatar/{stored_name}"}


@router.get("/avatar/{filename}")
def get_avatar_file(
    filename: str,
    current_user: User = Depends(get_current_user),
):
    # Strictly allow user to fetch their own avatar only
    if current_user.profile_picture != Path(filename).name:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Avatar not found.")
    path = safe_resolve_avatar_path(filename)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Avatar file not found.")
    return FileResponse(path)


@router.get("/activity", response_model=List[ActivityOut])
def get_activity_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ActivityHistory)
        .filter(ActivityHistory.user_id == current_user.id)
        .order_by(ActivityHistory.created_at.desc())
        .limit(30)
        .all()
    )


@router.get("/export-data")
def export_personal_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Privacy transparency endpoint returning all stored records belonging to the authenticated user."""
    profile = ensure_profile(db, current_user)
    prefs = ensure_preferences(db, current_user)
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    r_analyses = db.query(ResumeAnalysis).filter(ResumeAnalysis.user_id == current_user.id).all()
    jd_analyses = db.query(Analysis).filter(Analysis.user_id == current_user.id).all()
    saved_occs = db.query(SavedOccupation).filter(SavedOccupation.user_id == current_user.id).all()
    activities = (
        db.query(ActivityHistory)
        .filter(ActivityHistory.user_id == current_user.id)
        .order_by(ActivityHistory.created_at.desc())
        .limit(100)
        .all()
    )
    return {
        "account": serialize_profile_bundle(current_user, profile, prefs),
        "resumes": [
            {"id": r.id, "filename": r.filename, "file_type": r.file_type, "created_at": r.created_at}
            for r in resumes
        ],
        "resume_analyses": [
            {"id": a.id, "resume_id": a.resume_id, "predicted_category": a.predicted_category, "created_at": a.created_at}
            for a in r_analyses
        ],
        "job_match_analyses": [
            {"id": a.id, "resume_id": a.resume_id, "overall_score": a.overall_score, "created_at": a.created_at}
            for a in jd_analyses
        ],
        "saved_occupations": [
            {"id": s.id, "occupation_name": s.occupation_name, "esco_occupation_id": s.esco_occupation_id, "saved_at": s.saved_at}
            for s in saved_occs
        ],
        "recent_activity": [
            {"type": act.activity_type, "description": act.activity_description, "created_at": act.created_at}
            for act in activities
        ],
    }
