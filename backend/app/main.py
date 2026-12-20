import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.database import init_db
from app.routers import analysis, auth, chat, dashboard, intelligence, recommendations, reports, resume
from app.utils.career_advisor import get_llm_provider_status
from app.utils.ml_pipeline import get_pipeline_status
from app.utils.similarity_scorer import get_semantic_status
from app.utils.text_preprocessor import is_spacy_available

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s (%s)", settings.APP_NAME, settings.APP_ENV)
    init_db()
    settings.upload_path  # Ensure uploads dir exists
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "SkillMatch — AI-Powered Resume Analysis, Job Matching & Career Development Platform API. "
        "Note: Compatibility and ATS scores are application-defined analytical estimates."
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
app.include_router(resume.router, prefix=prefix)
app.include_router(analysis.router, prefix=prefix)
app.include_router(recommendations.router, prefix=prefix)
app.include_router(chat.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
app.include_router(reports.router, prefix=prefix)
app.include_router(intelligence.router, prefix=prefix)


@app.get("/", tags=["Health"])
def root():
    return {"name": settings.APP_NAME, "status": "running", "docs": "/docs"}


@app.get(f"{prefix}/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "environment": settings.APP_ENV,
        "spacy_available": is_spacy_available(),
        "semantic_model": get_semantic_status(),
        "career_advisor": get_llm_provider_status(),
        "intelligence_pipeline": get_pipeline_status(),
    }
