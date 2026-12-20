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
    last_name = Column(String(100), nullable=False)
    username = Column(String(80), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Persisted user preferences/settings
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

    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="user", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="user", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="user", cascade="all, delete-orphan")
    learning_progress = relationship("LearningProgress", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False, default=0)
    file_path = Column(String(500), nullable=False)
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
    resource_type = Column(String(60), nullable=False, default="search")  # "official_docs" | "platform_search" | "course"
    description = Column(Text, nullable=False, default="")
    # Only populated when verified from an API; left None otherwise (never fabricated)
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
    status = Column(String(40), nullable=False, default="not_started")  # not_started | in_progress | completed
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
    role = Column(String(20), nullable=False)  # "user" | "assistant"
    message = Column(Text, nullable=False)
    source_type = Column(String(40), nullable=False, default="user")  # "user" | "gemini" | "openai" | "rule_based_fallback"
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="chat_messages")
