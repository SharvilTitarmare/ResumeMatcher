import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Auth & User Schemas
# ---------------------------------------------------------------------------

class UserRegister(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    username: Optional[str] = Field(None, min_length=3, max_length=80)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    terms_accepted: Optional[bool] = True

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        if not re.match(r"^[A-Za-z0-9_.-]+$", v):
            raise ValueError("Username may only contain letters, numbers, dots, underscores, and hyphens.")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Password must include at least one letter and one number.")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)
    remember_me: bool = False


class UserProfileUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    username: Optional[str] = Field(None, min_length=3, max_length=80)
    email: Optional[EmailStr] = None

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        if not re.match(r"^[A-Za-z0-9_.-]+$", v):
            raise ValueError("Username may only contain letters, numbers, dots, underscores, and hyphens.")
        return v


class FullProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=40)
    location: Optional[str] = Field(None, max_length=160)
    professional_summary: Optional[str] = Field(None, max_length=3000)
    education: Optional[str] = Field(None, max_length=200)
    college: Optional[str] = Field(None, max_length=250)
    degree: Optional[str] = Field(None, max_length=200)
    specialization: Optional[str] = Field(None, max_length=200)
    graduation_year: Optional[int] = Field(None, ge=1950, le=2040)
    experience_level: Optional[str] = Field(None, max_length=80)
    technical_skills: Optional[List[str]] = None
    preferred_roles: Optional[List[str]] = None
    career_interests: Optional[List[str]] = None
    linkedin_url: Optional[str] = Field(None, max_length=300)
    github_url: Optional[str] = Field(None, max_length=300)
    portfolio_url: Optional[str] = Field(None, max_length=300)


class PreferencesUpdate(BaseModel):
    preferred_job_roles: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    preferred_work_mode: Optional[str] = Field(None, pattern="^(remote|hybrid|onsite|any)$")
    career_interests: Optional[List[str]] = None
    notification_preferences: Optional[Dict[str, Any]] = None


class OnboardingRequest(FullProfileUpdate):
    preferred_locations: Optional[List[str]] = None
    preferred_work_mode: Optional[str] = Field(None, pattern="^(remote|hybrid|onsite|any)$")
    skipped: bool = False


class LearningPreferencesSchema(BaseModel):
    target_role: str = ""
    preferred_providers: List[str] = Field(
        default_factory=lambda: ["Official Documentation", "FreeCodeCamp", "Coursera", "YouTube"]
    )
    difficulty_level: str = "intermediate"
    weekly_hours: int = Field(default=5, ge=1, le=60)


class UserSettingsUpdate(BaseModel):
    email_notifications: Optional[bool] = None
    learning_preferences: Optional[LearningPreferencesSchema] = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Password must include at least one letter and one number.")
        return v


class EmailChangeRequest(BaseModel):
    new_email: EmailStr
    current_password: str


class AccountDeleteRequest(BaseModel):
    password: str
    confirm_text: str = Field(..., min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Password must include at least one letter and one number.")
        return v


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    full_name: str
    username: str
    email: str
    profile_picture: Optional[str] = None
    is_active: bool
    onboarding_completed: bool = False
    last_login: Optional[datetime] = None
    email_notifications: bool
    learning_preferences: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


# ---------------------------------------------------------------------------
# Saved Occupations & Activity Schemas
# ---------------------------------------------------------------------------

class SaveOccupationRequest(BaseModel):
    occupation_name: str = Field(..., min_length=1, max_length=250)
    esco_occupation_id: str = Field(..., min_length=1, max_length=120)
    isco_group: Optional[str] = ""
    description: Optional[str] = ""
    required_skills: List[Any] = Field(default_factory=list)


class SavedOccupationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    occupation_name: str
    esco_occupation_id: str
    isco_group: Optional[str]
    description: Optional[str]
    required_skills: List[Any]
    saved_at: datetime


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    activity_type: str
    activity_description: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Resume Schemas
# ---------------------------------------------------------------------------

class ResumeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_type: str
    file_size: int
    processing_status: str = "completed"
    content_hash: Optional[str] = None
    extracted_skills: List[Any]
    personal_information: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ResumeDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    filename: str
    file_type: str
    file_size: int
    processing_status: str = "completed"
    content_hash: Optional[str] = None
    raw_text: str
    personal_information: Dict[str, Any]
    extracted_skills: List[Any]
    extracted_education: List[Any]
    extracted_experience: List[Any]
    extracted_projects: List[Any]
    extracted_certifications: List[Any]
    created_at: datetime
    updated_at: datetime
    duplicate_warning: Optional[str] = None


# ---------------------------------------------------------------------------
# Analysis Schemas
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    resume_id: int
    job_title: str = Field(..., min_length=2, max_length=200)
    company_name: Optional[str] = Field("", max_length=200)
    description: str = Field(..., min_length=30)
    required_experience: Optional[str] = Field("", max_length=120)
    required_education: Optional[str] = Field("", max_length=200)
    additional_requirements: Optional[str] = ""


class JobDescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_title: str
    company_name: Optional[str]
    description: str
    required_skills: List[Any]
    required_experience: Optional[str]
    required_education: Optional[str]
    additional_requirements: Optional[str]
    created_at: datetime


class AnalysisSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    resume_filename: Optional[str] = None
    job_title: str
    company_name: Optional[str] = ""
    overall_score: float
    ats_score: float
    matched_count: int
    missing_count: int
    semantic_available: bool
    experience_available: bool
    education_available: bool
    created_at: datetime


class AnalysisDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    resume_id: int
    resume_filename: Optional[str] = None
    job_description: JobDescriptionOut
    overall_score: float
    compatibility_category: str
    tfidf_score: Optional[float]
    keyword_score: Optional[float]
    semantic_score: Optional[float]
    semantic_available: bool
    semantic_model: Optional[str]
    skill_score: Optional[float]
    experience_score: Optional[float]
    experience_available: bool
    education_score: Optional[float]
    education_available: bool
    weights_used: Dict[str, Any]
    scoring_note: str
    matched_skills: List[Any]
    missing_skills: List[Any]
    additional_skills: List[Any]
    keyword_details: Dict[str, Any]
    experience_details: Dict[str, Any]
    education_details: Dict[str, Any]
    ats_score: float
    ats_feedback: Dict[str, Any]
    recommendations: List[Any] = Field(default_factory=list)
    created_at: datetime


# ---------------------------------------------------------------------------
# Recommendation & Progress Schemas
# ---------------------------------------------------------------------------

class RecommendationGenerateRequest(BaseModel):
    analysis_id: Optional[int] = None
    skills: Optional[List[str]] = None
    target_role: Optional[str] = ""


class LearningProgressUpdate(BaseModel):
    status: str = Field(..., pattern="^(not_started|in_progress|completed)$")
    progress_percentage: int = Field(..., ge=0, le=100)


class LearningProgressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recommendation_id: int
    status: str
    progress_percentage: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    updated_at: datetime


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: Optional[int]
    skill_name: str
    category: str
    course_title: str
    provider: str
    course_url: str
    resource_type: str
    description: str
    verified_price: Optional[str]
    verified_duration: Optional[str]
    verified_rating: Optional[float]
    relevance_score: float
    phase: int
    progress: Optional[LearningProgressOut] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Chat Schemas
# ---------------------------------------------------------------------------

class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=3000)


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    message: str
    source_type: str
    created_at: datetime


class ChatResponse(BaseModel):
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    provider_status: Dict[str, Any]


# ---------------------------------------------------------------------------
# Common
# ---------------------------------------------------------------------------

class MessageResponse(BaseModel):
    message: str
