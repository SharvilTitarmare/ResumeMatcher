from tests.conftest import SAMPLE_RESUME_TXT


def test_intelligence_status_and_esco_search(client, auth_headers):
    st = client.get("/api/intelligence/status")
    assert st.status_code == 200
    data = st.json()
    assert data["esco_available"] is True
    assert data["esco_occupations"] == 2942
    assert data["esco_skills"] == 13485
    assert data["classifier_available"] is True

    # ESCO skills & occupations search
    sk = client.get("/api/intelligence/esco/skills?q=python&limit=5", headers=auth_headers)
    assert sk.status_code == 200
    assert sk.json()["count"] >= 1

    occ = client.get("/api/intelligence/esco/occupations?q=software&limit=5", headers=auth_headers)
    assert occ.status_code == 200
    assert occ.json()["count"] >= 1
    first_id = occ.json()["results"][0]["id"]

    detail = client.get(f"/api/intelligence/esco/occupations/{first_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert "essential_skills" in detail.json()

    cats = client.get("/api/intelligence/esco/categories", headers=auth_headers)
    assert cats.status_code == 200
    assert cats.json()["count"] == 24


def test_resume_classification_and_full_ai_insights(client, auth_headers):
    up = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("alice.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    assert up.status_code == 201
    rid = up.json()["id"]

    clf = client.post(
        "/api/intelligence/classify",
        headers=auth_headers,
        json={"resume_id": rid, "top_k": 3},
    )
    assert clf.status_code == 200
    c_data = clf.json()
    assert c_data["available"] is True
    assert len(c_data["top_predictions"]) == 3
    assert 0.0 <= c_data["confidence"] <= 1.0

    full = client.post(f"/api/intelligence/analyze-resume/{rid}", headers=auth_headers)
    assert full.status_code == 200
    f_data = full.json()
    assert f_data["classification"]["available"] is True
    assert "esco_skills" in f_data
    assert "occupation_recommendations" in f_data

    metrics = client.get("/api/intelligence/model-metrics", headers=auth_headers)
    assert metrics.status_code == 200
    assert "all_models_full" in metrics.json()
    assert "all_models_masked" in metrics.json()
