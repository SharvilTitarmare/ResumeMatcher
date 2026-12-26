from tests.conftest import register_and_login


def test_user_registration_and_duplicate_prevention(client):
    token, user = register_and_login(client)
    assert token
    assert user["email"] == "alice@example.com"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "first_name": "Alice",
            "last_name": "Two",
            "username": "alice_two",
            "email": "alice@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    assert dup.status_code == 409


def test_login_valid_and_invalid_password(client):
    register_and_login(client)

    ok = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPass1"},
    )
    assert ok.status_code == 200
    assert "access_token" in ok.json()

    bad = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword9"},
    )
    assert bad.status_code == 401


def test_jwt_verification_and_profile_settings_persistence(client, auth_headers):
    # Clear HttpOnly cookie set during fixture registration so we truly test unauthenticated access
    client.cookies.clear()
    # Missing/invalid token rejected
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401

    me = client.get("/api/auth/me", headers=auth_headers)
    assert me.status_code == 200
    assert me.json()["username"] == "alice_dev"

    # Update profile
    upd = client.put(
        "/api/auth/profile",
        headers=auth_headers,
        json={"first_name": "Alicia", "last_name": "Updated"},
    )
    assert upd.status_code == 200
    assert upd.json()["first_name"] == "Alicia"

    # Persist settings
    s_upd = client.put(
        "/api/auth/settings",
        headers=auth_headers,
        json={
            "email_notifications": False,
            "learning_preferences": {
                "target_role": "ML Engineer",
                "preferred_providers": ["Official Documentation", "Coursera"],
                "difficulty_level": "advanced",
                "weekly_hours": 10,
            },
        },
    )
    assert s_upd.status_code == 200
    assert s_upd.json()["email_notifications"] is False
    assert s_upd.json()["learning_preferences"]["target_role"] == "ML Engineer"

    # Forgot & Reset password flow
    fp = client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    assert fp.status_code == 200
    dev_token = fp.json()["dev_reset_token"]
    rp = client.post(
        "/api/auth/reset-password",
        json={
            "token": dev_token,
            "new_password": "NewStrongPass2",
            "confirm_password": "NewStrongPass2",
        },
    )
    assert rp.status_code == 200
    login_new = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "NewStrongPass2"},
    )
    assert login_new.status_code == 200
