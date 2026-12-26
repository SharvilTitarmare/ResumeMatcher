import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user
from app.database import get_db, init_db
from app.models import User
from app.routers import (
    account,
    analysis,
    auth,
    career,
    chat,
    dashboard,
    intelligence,
    profile,
    recommendations,
    reports,
    resume,
)
from app.utils.career_advisor import get_llm_provider_status
from app.utils.ml_pipeline import get_pipeline_status
from app.utils.similarity_scorer import get_semantic_status
from app.utils.text_preprocessor import is_spacy_available

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s (%s)", settings.APP_NAME, settings.APP_ENV)
    init_db()
    settings.upload_path
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description=(
        "SkillMatch AI — Multi-user Career Intelligence Platform with local auth, SQLite/PostgreSQL persistence, "
        "trained resume classification, ESCO v1.0.8 knowledge base, and multi-factor job analysis."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


prefix = settings.API_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(profile.router, prefix=prefix)
app.include_router(career.router, prefix=prefix)
app.include_router(account.router, prefix=prefix)
app.include_router(resume.router, prefix=prefix)
app.include_router(resume.resumes_alias_router, prefix=prefix)
app.include_router(analysis.router, prefix=prefix)
app.include_router(recommendations.router, prefix=prefix)
app.include_router(chat.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
app.include_router(reports.router, prefix=prefix)
app.include_router(intelligence.router, prefix=prefix)
app.include_router(intelligence.analyses_router, prefix=prefix)


# Convenience REST endpoint matching POST /api/resumes/{id}/analyze
@app.post(f"{prefix}/resumes/{{resume_id}}/analyze", tags=["Resumes (REST)"])
def analyze_resume_rest(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return intelligence.run_and_persist_resume_analysis(resume_id, current_user, db)


@app.get("/", tags=["Health"])
def root():
    return {"name": settings.APP_NAME, "version": "2.0.0", "status": "running", "docs": "/docs"}


@app.get(f"{prefix}/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "environment": settings.APP_ENV,
        "database": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
        "spacy_available": is_spacy_available(),
        "semantic_model": get_semantic_status(),
        "career_advisor": get_llm_provider_status(),
        "intelligence_pipeline": get_pipeline_status(),
    }
