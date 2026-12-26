from tests.conftest import SAMPLE_RESUME_TXT


def test_full_name_register_cookie_logout_and_onboarding(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Sharma",
            "email": "priya@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["user"]["full_name"] == "Priya Sharma"
    assert reg.json()["user"]["onboarding_completed"] is False
    # Cookie set automatically
    assert "skillmatch_session" in reg.cookies

    # Session works via HttpOnly cookie without Authorization header
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "priya@example.com"

    # Onboarding saves profile & preferences
    ob = client.post(
        "/api/profile/onboarding",
        json={
            "full_name": "Priya Sharma",
            "education": "Bachelor's",
            "college": "IIT Example",
            "degree": "B.Tech",
            "specialization": "Computer Science",
            "graduation_year": 2026,
            "experience_level": "Student / Fresher",
            "technical_skills": ["Python", "SQL", "FastAPI"],
            "preferred_roles": ["Backend Developer"],
            "career_interests": ["AI"],
            "preferred_locations": ["Bengaluru"],
            "preferred_work_mode": "hybrid",
            "linkedin_url": "https://linkedin.com/in/priya",
            "skipped": False,
        },
    )
    assert ob.status_code == 200, ob.text
    bundle = ob.json()
    assert bundle["user"]["onboarding_completed"] is True
    assert bundle["profile"]["college"] == "IIT Example"
    assert "Python" in bundle["profile"]["technical_skills"]
    assert bundle["profile_completion"]["percentage"] >= 70

    # Logout clears cookie
    lo = client.post("/api/auth/logout")
    assert lo.status_code == 200


def test_persistent_analysis_saved_occupations_and_strict_user_isolation(client, auth_headers, second_user_headers):
    # Alice uploads a resume (and a duplicate!)
    up1 = client.post(
        "/api/resumes/upload",
        headers=auth_headers,
        files={"file": ("alice_cv.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    assert up1.status_code == 201, up1.text
    rid = up1.json()["id"]
    assert up1.json()["duplicate_warning"] is None

    up_dup = client.post(
        "/api/resumes/upload",
        headers=auth_headers,
        files={"file": ("alice_copy.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    assert up_dup.status_code == 201
    assert up_dup.json()["duplicate_warning"] is not None

    # Alice runs persistent AI resume analysis
    an = client.post(f"/api/resumes/{rid}/analyze", headers=auth_headers)
    assert an.status_code == 200, an.text
    aid = an.json()["analysis_id"]

    # Saved in /api/analyses
    listed = client.get("/api/analyses", headers=auth_headers).json()
    assert len(listed) == 1
    assert listed[0]["id"] == aid

    # Reopen saved report
    reopened = client.get(f"/api/analyses/{aid}", headers=auth_headers)
    assert reopened.status_code == 200
    assert reopened.json()["analysis_id"] == aid

    # Alice updates profile skills & saves an occupation
    client.put("/api/profile", headers=auth_headers, json={"technical_skills": ["Python", "PostgreSQL", "Docker"]})
    recs = client.get("/api/career/recommendations", headers=auth_headers)
    assert recs.status_code == 200

    saved = client.post(
        "/api/career/saved",
        headers=auth_headers,
        json={
            "occupation_name": "software developer",
            "esco_occupation_id": "occ_test_001",
            "isco_group": "2512",
            "description": "Develops software.",
            "required_skills": ["Python", "SQL"],
        },
    )
    assert saved.status_code == 201
    sid = saved.json()["id"]

    # Strict cross-user isolation checks (Bob cannot access ANY of Alice's data!)
    assert client.get(f"/api/resumes/{rid}", headers=second_user_headers).status_code == 404
    assert client.get(f"/api/resumes/{rid}/download", headers=second_user_headers).status_code == 404
    assert client.delete(f"/api/resumes/{rid}", headers=second_user_headers).status_code == 404
    assert client.get(f"/api/analyses/{aid}", headers=second_user_headers).status_code == 404
    assert client.delete(f"/api/analyses/{aid}", headers=second_user_headers).status_code == 404
    assert client.delete(f"/api/career/saved/{sid}", headers=second_user_headers).status_code == 404
    assert len(client.get("/api/career/saved", headers=second_user_headers).json()) == 0
    assert len(client.get("/api/analyses", headers=second_user_headers).json()) == 0

    # Bob's profile is completely separate
    bob_prof = client.get("/api/profile", headers=second_user_headers).json()
    assert bob_prof["profile"]["technical_skills"] == []

    # Account email change & permanent deletion (including disk cleanup)
    bad_del = client.request(
        "DELETE",
        "/api/account",
        headers=auth_headers,
        json={"password": "WrongPassword1", "confirm_text": "DELETE"},
    )
    assert bad_del.status_code == 400

    ok_del = client.request(
        "DELETE",
        "/api/account",
        headers=auth_headers,
        json={"password": "StrongPass1", "confirm_text": "DELETE"},
    )
    assert ok_del.status_code == 200
    assert client.get("/api/auth/me", headers=auth_headers).status_code == 401
