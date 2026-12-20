from tests.conftest import SAMPLE_JD, SAMPLE_RESUME_TXT


def test_recommendations_generation_and_progress_tracking(client, auth_headers):
    up = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("alice.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    resume_id = up.json()["id"]

    an = client.post(
        "/api/analysis/analyze",
        headers=auth_headers,
        json={
            "resume_id": resume_id,
            "job_title": "Cloud Backend Developer",
            "description": SAMPLE_JD,
        },
    ).json()

    # Skill lookup omits unverified pricing/rating/duration
    lookup = client.get("/api/recommendations/Docker", headers=auth_headers)
    assert lookup.status_code == 200
    resources = lookup.json()["resources"]
    assert len(resources) >= 3
    assert all(r["verified_price"] is None and r["verified_rating"] is None for r in resources)

    # List saved recommendations & roadmap
    recs = client.get(f"/api/recommendations/?analysis_id={an['id']}", headers=auth_headers).json()
    assert len(recs) > 0
    rec_id = recs[0]["id"]

    rm = client.get(f"/api/recommendations/roadmap?analysis_id={an['id']}", headers=auth_headers).json()
    assert len(rm["phases"]) >= 1

    # Update learning progress
    prog = client.post(
        f"/api/recommendations/{rec_id}/progress",
        headers=auth_headers,
        json={"status": "in_progress", "progress_percentage": 60},
    )
    assert prog.status_code == 200
    assert prog.json()["progress_percentage"] == 60
    assert prog.json()["status"] == "in_progress"
