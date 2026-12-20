from app.utils.ats_analyzer import analyze_ats
from app.utils.keyword_analyzer import analyze_keywords
from app.utils.similarity_scorer import compute_tfidf_similarity, compute_weighted_overall_score
from app.utils.skill_extractor import compare_skills, extract_skills
from tests.conftest import SAMPLE_JD, SAMPLE_RESUME_TXT


def test_unit_tfidf_keyword_skill_and_weighted_scoring():
    sim = compute_tfidf_similarity(SAMPLE_RESUME_TXT, SAMPLE_JD)
    assert 0.0 < sim <= 1.0

    kw = analyze_keywords(SAMPLE_RESUME_TXT, SAMPLE_JD)
    assert 0.0 <= kw["keyword_score"] <= 1.0
    assert kw["total_keywords"] > 0

    r_skills = extract_skills(SAMPLE_RESUME_TXT)
    j_skills = extract_skills(SAMPLE_JD)
    cmp_res = compare_skills(r_skills, j_skills)
    matched_names = {s["name"] for s in cmp_res["matched_skills"]}
    missing_names = {s["name"] for s in cmp_res["missing_skills"]}
    assert "Python" in matched_names
    assert "FastAPI" in matched_names
    assert "Kubernetes" in missing_names
    assert "TypeScript" in missing_names

    # Full weighted formula check: 0.25*0.8 + 0.20*0.5 + 0.20*0.9 + 0.25*0.6 + 0.10*1.0 = 0.73 -> 73.0
    full = compute_weighted_overall_score(0.8, 0.5, 0.9, 0.6, 1.0)
    assert full["overall_score"] == 73.0
    assert full["unavailable_components"] == []

    # Renormalization when semantic & experience are unavailable
    partial = compute_weighted_overall_score(0.8, 0.8, None, 0.8, None)
    assert partial["overall_score"] == 80.0
    assert set(partial["unavailable_components"]) == {"semantic", "experience"}
    assert abs(sum(partial["weights_used"].values()) - 1.0) < 0.01

    ats = analyze_ats(
        SAMPLE_RESUME_TXT,
        {"email": "alice@example.com", "phone": "(555) 123-4567"},
        ["summary", "skills", "experience", "education", "projects"],
        cmp_res["missing_skills"],
        kw,
    )
    assert 0.0 <= ats["ats_score"] <= 100.0
    assert len(ats["feedback"]) >= 1


def test_full_analysis_storage_pdf_and_authorization(client, auth_headers, second_user_headers):
    up = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("alice.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    resume_id = up.json()["id"]

    resp = client.post(
        "/api/analysis/analyze",
        headers=auth_headers,
        json={
            "resume_id": resume_id,
            "job_title": "Full-Stack Python Developer",
            "company_name": "Acme Corp",
            "description": SAMPLE_JD,
            "required_experience": "2 years",
            "required_education": "Bachelor's in Computer Science",
        },
    )
    assert resp.status_code == 201, resp.text
    analysis = resp.json()
    aid = analysis["id"]

    assert 0.0 <= analysis["overall_score"] <= 100.0
    assert analysis["tfidf_score"] is not None
    assert analysis["keyword_score"] is not None
    assert analysis["skill_score"] is not None
    assert analysis["experience_available"] is True
    assert analysis["education_available"] is True
    assert len(analysis["missing_skills"]) > 0
    assert len(analysis["recommendations"]) > 0

    # Dashboard reflects real DB values
    ov = client.get("/api/dashboard/overview", headers=auth_headers).json()
    assert ov["total_resumes"] == 1
    assert ov["total_analyses"] == 1
    assert ov["average_score"] == analysis["overall_score"]

    # PDF report downloads cleanly
    pdf_resp = client.get(f"/api/reports/{aid}/pdf", headers=auth_headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # Authorization: second user blocked from viewing analysis or PDF
    assert client.get(f"/api/analysis/{aid}", headers=second_user_headers).status_code == 404
    assert client.get(f"/api/reports/{aid}/pdf", headers=second_user_headers).status_code == 404
