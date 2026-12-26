from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False, default="")
    username = Column(String(80), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    profile_picture = Column(String(500), nullable=True)  # stored filename inside uploads/avatars
    is_active = Column(Boolean, default=True, nullable=False)
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    terms_accepted_at = Column(DateTime(timezone=True), nullable=True)
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Legacy/quick user preferences kept for backward compatibility
    email_notifications = Column(Boolean, default=True, nullable=False)
    learning_preferences = Column(
        JSON,
        default=lambda: {
            "target_role": "",
            "preferred_providers": ["Official Documentation", "FreeCodeCamp", "Coursera", "YouTube"],
            "difficulty_level": "intermediate",
            "weekly_hours": 5,
        },
        nullable=False,
    )

    # Password reset token storage (hashed, never plain text)
    reset_token_hash = Column(String(255), nullable=True)
    reset_token_expires_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    preferences = relationship("UserPreferences", back_populates="user", uselist=False, cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    resume_analyses = relationship("ResumeAnalysis", back_populates="user", cascade="all, delete-orphan")
    saved_occupations = relationship("SavedOccupation", back_populates="user", cascade="all, delete-orphan")
    activities = relationship("ActivityHistory", back_populates="user", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="user", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="user", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="user", cascade="all, delete-orphan")
    learning_progress = relationship("LearningProgress", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or self.username


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    phone = Column(String(40), nullable=True, default="")
    location = Column(String(160), nullable=True, default="")
    professional_summary = Column(Text, nullable=True, default="")
    education = Column(String(200), nullable=True, default="")
    college = Column(String(250), nullable=True, default="")
    degree = Column(String(200), nullable=True, default="")
    specialization = Column(String(200), nullable=True, default="")
    graduation_year = Column(Integer, nullable=True)
    experience_level = Column(String(80), nullable=True, default="")  # e.g., Student/Fresher, Entry-level, Mid-level, Senior
    technical_skills = Column(JSON, default=list, nullable=False)
    preferred_roles = Column(JSON, default=list, nullable=False)
    career_interests = Column(JSON, default=list, nullable=False)
    linkedin_url = Column(String(300), nullable=True, default="")
    github_url = Column(String(300), nullable=True, default="")
    portfolio_url = Column(String(300), nullable=True, default="")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")


class UserPreferences(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    preferred_job_roles = Column(JSON, default=list, nullable=False)
    preferred_locations = Column(JSON, default=list, nullable=False)
    preferred_work_mode = Column(String(40), nullable=True, default="hybrid")  # remote | hybrid | onsite | any
    career_interests = Column(JSON, default=list, nullable=False)
    notification_preferences = Column(
        JSON,
        default=lambda: {
            "email_updates": True,
            "analysis_alerts": True,
            "skill_gap_reminders": False,
        },
        nullable=False,
    )
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="preferences")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    file_path = Column(String(500), nullable=False)
    content_hash = Column(String(64), nullable=True, index=True)  # SHA-256 for duplicate detection
    processing_status = Column(String(40), nullable=False, default="completed")
    raw_text = Column(Text, nullable=False, default="")

    personal_information = Column(JSON, default=dict, nullable=False)
    extracted_skills = Column(JSON, default=list, nullable=False)
    extracted_education = Column(JSON, default=list, nullable=False)
    extracted_experience = Column(JSON, default=list, nullable=False)
    extracted_projects = Column(JSON, default=list, nullable=False)
    extracted_certifications = Column(JSON, default=list, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="resumes")
    analyses = relationship("Analysis", back_populates="resume", cascade="all, delete-orphan")
    resume_analyses = relationship("ResumeAnalysis", back_populates="resume", cascade="all, delete-orphan")


class ResumeAnalysis(Base):
    """Persistent AI/ML resume classification + ESCO skill extraction + occupation recommendations."""

    __tablename__ = "resume_analyses"
    __table_args__ = (Index("ix_resume_analyses_user_created", "user_id", "created_at"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    predicted_category = Column(String(120), nullable=True)
    confidence = Column(Float, nullable=True)
    top_predictions = Column(JSON, default=list, nullable=False)
    extracted_skills = Column(JSON, default=list, nullable=False)  # curated SkillMatch skills
    esco_skills = Column(JSON, default=list, nullable=False)       # standardized ESCO skills
    education_details = Column(JSON, default=list, nullable=False)
    experience_details = Column(JSON, default=list, nullable=False)
    recommended_occupations = Column(JSON, default=list, nullable=False)
    identified_skill_gaps = Column(JSON, default=list, nullable=False)
    analysis_results = Column(JSON, default=dict, nullable=False)  # full snapshot payload
    model_version = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="resume_analyses")
    resume = relationship("Resume", back_populates="resume_analyses")


class SavedOccupation(Base):
    __tablename__ = "saved_occupations"
    __table_args__ = (
        UniqueConstraint("user_id", "esco_occupation_id", name="uq_user_saved_occupation"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    occupation_name = Column(String(250), nullable=False)
    esco_occupation_id = Column(String(120), nullable=False, index=True)
    isco_group = Column(String(40), nullable=True, default="")
    description = Column(Text, nullable=True, default="")
    required_skills = Column(JSON, default=list, nullable=False)
    saved_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="saved_occupations")


class ActivityHistory(Base):
    __tablename__ = "activity_history"
    __table_args__ = (Index("ix_activity_user_created", "user_id", "created_at"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_type = Column(String(80), nullable=False, index=True)
    activity_description = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="activities")


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_title = Column(String(200), nullable=False)
    company_name = Column(String(200), nullable=True, default="")
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, default=list, nullable=False)
    required_experience = Column(String(120), nullable=True, default="")
    required_education = Column(String(200), nullable=True, default="")
    additional_requirements = Column(Text, nullable=True, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="job_descriptions")
    analyses = relationship("Analysis", back_populates="job_description", cascade="all, delete-orphan")


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    job_description_id = Column(
        Integer, ForeignKey("job_descriptions.id", ondelete="CASCADE"), nullable=False, index=True
    )

    overall_score = Column(Float, nullable=False)  # 0 - 100
    tfidf_score = Column(Float, nullable=True)  # 0 - 1
    keyword_score = Column(Float, nullable=True)  # 0 - 1
    semantic_score = Column(Float, nullable=True)  # 0 - 1 or None if model unavailable
    semantic_available = Column(Boolean, default=False, nullable=False)
    semantic_model = Column(String(200), nullable=True)
    skill_score = Column(Float, nullable=True)  # 0 - 1 or None if JD has no detected skills
    experience_score = Column(Float, nullable=True)  # 0 - 1 or None if requirement unavailable
    experience_available = Column(Boolean, default=False, nullable=False)
    education_score = Column(Float, nullable=True)  # 0 - 1 or None if requirement unavailable
    education_available = Column(Boolean, default=False, nullable=False)

    weights_used = Column(JSON, default=dict, nullable=False)
    scoring_note = Column(Text, default="", nullable=False)

    matched_skills = Column(JSON, default=list, nullable=False)
    missing_skills = Column(JSON, default=list, nullable=False)
    additional_skills = Column(JSON, default=list, nullable=False)
    keyword_details = Column(JSON, default=dict, nullable=False)
    experience_details = Column(JSON, default=dict, nullable=False)
    education_details = Column(JSON, default=dict, nullable=False)

    ats_score = Column(Float, nullable=False, default=0.0)
    ats_feedback = Column(JSON, default=dict, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="analyses")
    resume = relationship("Resume", back_populates="analyses")
    job_description = relationship("JobDescription", back_populates="analyses")
    recommendations = relationship("Recommendation", back_populates="analysis", cascade="all, delete-orphan")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=True, index=True)
    skill_name = Column(String(120), nullable=False, index=True)
    category = Column(String(120), nullable=False, default="General")
    course_title = Column(String(300), nullable=False)
    provider = Column(String(120), nullable=False)
    course_url = Column(String(1000), nullable=False)
    resource_type = Column(String(60), nullable=False, default="search")
    description = Column(Text, nullable=False, default="")
    verified_price = Column(String(60), nullable=True)
    verified_duration = Column(String(80), nullable=True)
    verified_rating = Column(Float, nullable=True)
    relevance_score = Column(Float, nullable=False, default=0.8)
    phase = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="recommendations")
    analysis = relationship("Analysis", back_populates="recommendations")
    progress = relationship(
        "LearningProgress", back_populates="recommendation", uselist=False, cascade="all, delete-orphan"
    )


class LearningProgress(Base):
    __tablename__ = "learning_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "recommendation_id", name="uq_user_recommendation_progress"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation_id = Column(
        Integer, ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = Column(String(40), nullable=False, default="not_started")
    progress_percentage = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="learning_progress")
    recommendation = relationship("Recommendation", back_populates="progress")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (Index("ix_chat_user_created", "user_id", "created_at"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    source_type = Column(String(40), nullable=False, default="user")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="chat_messages")
