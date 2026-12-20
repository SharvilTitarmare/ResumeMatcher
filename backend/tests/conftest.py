import os
import tempfile
from pathlib import Path

import pytest

# Configure isolated test environment BEFORE importing app modules
_tmp_dir = tempfile.mkdtemp(prefix="skillmatch_test_")
_test_db_path = Path(_tmp_dir) / "test_skillmatch.db"
os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = f"sqlite:///{_test_db_path.as_posix()}"
os.environ["UPLOAD_DIR"] = str(Path(_tmp_dir) / "uploads")
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-1234567890"
os.environ["LLM_PROVIDER"] = "none"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def register_and_login(
    client: TestClient,
    email: str = "alice@example.com",
    username: str = "alice_dev",
    password: str = "StrongPass1",
) -> tuple[str, dict]:
    resp = client.post(
        "/api/auth/register",
        json={
            "first_name": "Alice",
            "last_name": "Tester",
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], data["user"]


@pytest.fixture
def auth_headers(client):
    token, _ = register_and_login(client)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def second_user_headers(client):
    token, _ = register_and_login(
        client, email="bob@example.com", username="bob_dev", password="StrongPass2"
    )
    return {"Authorization": f"Bearer {token}"}


SAMPLE_RESUME_TXT = """Alice Tester
alice@example.com | (555) 123-4567 | linkedin.com/in/alicetester

Professional Summary
Backend engineer with 3 years of experience building scalable REST APIs and data pipelines using Python, FastAPI, and SQL.

Skills
Python, FastAPI, Flask, SQL, PostgreSQL, React, JS, ML, Git, Docker, Pytest, Communication, Teamwork

Experience
Software Engineer | Acme Tech | Jan 2022 - Present
- Developed 12 REST API endpoints using FastAPI and SQLAlchemy, improving response latency by 30%.
- Implemented automated unit testing with Pytest and reduced bug escapes by 25%.
- Deployed containerized microservices with Docker and Linux.

Software Engineering Intern | Beta Labs | Jun 2021 - Dec 2021
- Built internal analytics scripts using Python and Pandas.

Education
Bachelor of Technology in Computer Science, State University, 2021

Projects
Skill Tracker App - Built a React and FastAPI application with JWT authentication and SQLite persistence.
"""

SAMPLE_JD = """We are seeking a Full-Stack Python Developer with 2+ years of experience.
Required skills: Python, FastAPI, PostgreSQL, React, TypeScript, Docker, Kubernetes, AWS, Redis, Pytest, REST APIs.
Education: Bachelor's degree in Computer Science or related field.
Responsibilities:
- Design and build scalable backend APIs using FastAPI and PostgreSQL.
- Develop responsive frontend interfaces using React and TypeScript.
- Deploy and manage services using Docker, Kubernetes, and AWS.
- Write comprehensive automated tests with Pytest and improve CI/CD pipelines.
"""
