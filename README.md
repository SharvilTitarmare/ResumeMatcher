<<<<<<< HEAD
# SkillMatch — AI-Powered Resume Analysis, Job Matching & Career Development Platform

SkillMatch is a full-stack application built with **FastAPI**, **React (Vite + Material UI)**, **SQLAlchemy**, **Scikit-learn**, and **Sentence Transformers**. It helps candidates evaluate resumes against target job descriptions, identify skill gaps, review heuristic ATS feedback, track structured learning roadmaps, consult a contextual career advisor, and export PDF analysis reports.

> **Transparency Note:** Compatibility scores and ATS readiness scores are application-defined analytical estimates, not proprietary vendor ATS scores or guarantees of hiring outcomes.

---

## 1. Key Features

- **JWT Authentication & Security:** Registration, login, bcrypt password hashing, JWT access tokens with expiration, profile editing, password change, forgot/reset password flow, and persisted user settings.
- **Multi-Format Resume Management:** Drag-and-drop upload for **PDF** (`pdfplumber` + `PyPDF2` fallback), **DOCX** (`python-docx`), and **TXT** with MIME/extension/magic-byte validation, file size checks (10 MB), path-traversal protection, preview, reprocessing, and deletion.
- **Categorized Skill Extraction:** Dictionary across 9 categories (Programming Languages, Frontend, Backend, Databases, AI & ML, Cloud & DevOps, Data & Analytics, Testing, Soft Skills) with word-boundary regex matching, synonym/abbreviation resolution (`JS` → `JavaScript`, `Postgres` → `PostgreSQL`, `ML` → `Machine Learning`), and strict context guards for short tokens (`C`, `R`, `Go`, `Java` vs `JavaScript`).
- **Multi-Factor Compatibility Scoring:** Combines TF-IDF cosine similarity, TF-IDF-weighted keyword overlap, real Sentence-Transformer semantic similarity (when a model is loaded), skill matching, and experience comparison.
- **Experience & Education Analysis:** Tracks full-time vs. internship experience separately and marks experience/education comparison **unavailable** whenever job requirements or candidate credentials are absent (never assigns fixed placeholder scores).
- **Heuristic ATS Feedback:** Checks contact info, standard section headings, missing keywords, quantifiable achievements, strong action verbs, bullet formatting, and configurable resume word-count thresholds.
- **Learning Recommendations & Roadmaps:** Generates direct links to official documentation and live provider search pages (FreeCodeCamp, Coursera, Udemy, YouTube, AWS Skill Builder, Microsoft Learn, Google Cloud Skills Boost) organized into 5 phases with persisted progress tracking. Prices, durations, and ratings are **never fabricated**.
- **Contextual Career Advisor:** Chat interface grounded in the user's actual skills and latest analysis. Supports optional **Gemini** or **OpenAI** LLM integration via environment variables and honestly labels responses as `rule_based_fallback` when no LLM key is configured.
- **Dashboard & Analytics:** Real SQLAlchemy-backed stats cards and 4 Chart.js visualizations (Match Score History, Skills Distribution, Matched vs. Missing Skills, Analysis Activity) with genuine empty states.
- **PDF Report Export:** Styled multi-section downloadable PDF reports generated with **ReportLab**.

---

## 2. Weighted Scoring Formula

All individual component scores are normalized to `[0, 1]`:

```
S = 0.25·T + 0.20·K + 0.20·M + 0.25·R + 0.10·E
```

- `T` = TF-IDF cosine similarity (unigrams + bigrams, English stop words, max 5,000 features)
- `K` = TF-IDF-weighted job-description keyword overlap
- `M` = Sentence-Transformer semantic similarity (`all-MiniLM-L6-v2` or a locally cached compatible model)
- `R` = Skill match ratio (`matched required skills / total required skills`)
- `E` = Experience match (full-time years vs. extracted job requirement; internships tracked separately)

If any component is unavailable (e.g., no SentenceTransformer model loaded or no experience requirement in the job description), it is **excluded**, marked **Unavailable** in the UI/API, and the remaining weights are proportionally renormalized to sum to 100%. The exact `weights_used` and `scoring_note` are stored in the database and displayed on the results page.

---

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite, Material UI (MUI v6), React Router DOM, Axios, Chart.js & react-chartjs-2, React Hook Form, Lucide React |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic v2, Pydantic Settings, Alembic, bcrypt, python-jose (JWT) |
| **Database** | SQLite (local development) / PostgreSQL (production via Docker Compose) |
| **AI / ML & Docs** | Scikit-learn, NumPy, Sentence Transformers, spaCy (optional model), pdfplumber, PyPDF2, python-docx, ReportLab |
| **Testing & DevOps** | Pytest, Vitest + React Testing Library, Docker, Docker Compose, Nginx |

---

## 4. Database Schema (SQLite Local / PostgreSQL Production)

Database file (local default): `backend/skillmatch.db` (auto-initialized on startup, no paid cloud DB required).

- `users`: profile, bcrypt `hashed_password`, `profile_picture`, `onboarding_completed`, `terms_accepted_at`, `last_login`, hashed password reset tokens
- `user_profiles`: `phone`, `location`, `professional_summary`, `education`, `college`, `degree`, `specialization`, `graduation_year`, `experience_level`, `technical_skills`, `preferred_roles`, `career_interests`, `linkedin_url`, `github_url`, `portfolio_url`
- `user_preferences`: `preferred_job_roles`, `preferred_locations`, `preferred_work_mode`, `career_interests`, `notification_preferences`
- `resumes`: metadata, SHA-256 `content_hash` (duplicate upload notice), `processing_status`, `raw_text`, parsed contact/skills/education/experience/projects/certifications
- `resume_analyses`: persistent AI classification results (`predicted_category`, `confidence`, `top_predictions`), curated + ESCO skills, recommended occupations, identified skill gaps, `model_version`
- `saved_occupations`: per-user bookmarked ESCO occupations with required skills
- `activity_history`: per-user audit/activity feed (`register`, `login`, `logout`, `resume_upload`, `resume_analysis`, `profile_update`, `save_occupation`, etc.)
- `job_descriptions`, `analyses`, `recommendations`, `learning_progress`, `chat_messages`

---

## 5. API Endpoints

- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `PUT /api/auth/profile`, `PUT /api/auth/settings`, `POST /api/auth/change-password`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`
- **Profile & Personalization:** `GET /api/profile`, `PUT /api/profile`, `POST /api/profile/onboarding`, `PUT /api/profile/preferences`, `POST /api/profile/avatar`, `GET /api/profile/avatar/{filename}`, `GET /api/profile/activity`, `GET /api/profile/export-data`
- **Account Management:** `PUT /api/account/password`, `PUT /api/account/email`, `DELETE /api/account`
- **Resumes:** `POST /api/resume/upload` (alias `/api/resumes/upload`), `GET /api/resume/` (`/api/resumes`), `GET /api/resume/{id}`, `GET /api/resume/{id}/download`, `DELETE /api/resume/{id}`, `POST /api/resume/{id}/reprocess`, `POST /api/resumes/{id}/analyze`
- **Persistent AI Analyses:** `GET /api/analyses`, `GET /api/analyses/{id}`, `DELETE /api/analyses/{id}`
- **AI Intelligence & ESCO:** `GET /api/intelligence/status`, `GET /api/intelligence/model-metrics`, `POST /api/intelligence/classify`, `POST /api/intelligence/analyze-resume/{resume_id}`, `GET /api/intelligence/esco/skills`, `GET /api/intelligence/esco/occupations`, `GET /api/intelligence/esco/occupations/{occ_id}`, `GET /api/intelligence/esco/categories`
- **Career & Saved Occupations:** `GET /api/career/recommendations`, `GET /api/career/occupations`, `POST /api/career/saved`, `GET /api/career/saved`, `DELETE /api/career/saved/{id}`
- **JD Matching Analysis:** `POST /api/analysis/analyze`, `GET /api/analysis/`, `GET /api/analysis/{analysis_id}`, `DELETE /api/analysis/{analysis_id}`
- **Recommendations:** `GET /api/recommendations/`, `GET /api/recommendations/roadmap`, `GET /api/recommendations/{skill_name}`, `POST /api/recommendations/generate`, `POST /api/recommendations/{recommendation_id}/progress`
- **Chat:** `GET /api/chat/status`, `POST /api/chat/message`, `GET /api/chat/history`, `DELETE /api/chat/history`
- **Dashboard:** `GET /api/dashboard/overview`, `GET /api/dashboard/analytics`, `GET /api/dashboard/recent-activity`
- **Reports:** `GET /api/reports/{analysis_id}/pdf`
- **Health:** `GET /api/health`

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

---

## 6. Running Locally

### Backend

```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
# Optional: python -m spacy download en_core_web_sm
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

The frontend runs on `http://localhost:5173` and proxies `/api` requests to `http://127.0.0.1:8000`.

### Docker Compose (PostgreSQL + Backend + Frontend)

```bash
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API Docs: `http://localhost:8000/docs`

### Database Migrations (Alembic)

```bash
cd backend
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

---

## 7. Running Automated Tests

```bash
# Backend (Pytest with isolated temporary SQLite DB)
cd backend
pytest -v

# Frontend (Vitest + React Testing Library)
cd frontend
npm test
```

---

## 8. Known Limitations & Future Enhancements

- If `en_core_web_sm` is not installed locally, text preprocessing gracefully uses a curated stop-word & regex fallback.
- If `all-MiniLM-L6-v2` cannot be downloaded offline, SkillMatch automatically uses a compatible locally cached Sentence-Transformer model (or marks semantic similarity unavailable if none is cached).
- Password reset returns `dev_reset_token` in development/testing mode; connect an SMTP service for production email delivery.
- Course links point to official documentation and live provider search pages; connect Udemy/Coursera APIs to display verified live prices, durations, and ratings.
- Career Advisor uses a transparent rule-based contextual fallback unless `GEMINI_API_KEY` or `OPENAI_API_KEY` is configured.
=======
# ResumeMatcher
SkillMatch AI is an ML-powered resume analysis and job matching platform that classifies resumes, extracts skills using NLP, maps them to the ESCO framework, and identifies suitable job roles and skill gaps to support smarter, data-driven career decisions.
>>>>>>> bdda3be5ba75a548f4f031671bf3fd5678d9af04
