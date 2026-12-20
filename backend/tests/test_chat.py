from tests.conftest import SAMPLE_JD, SAMPLE_RESUME_TXT


def test_contextual_chat_advisor_and_isolation(client, auth_headers, second_user_headers):
    up = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("alice.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    resume_id = up.json()["id"]
    client.post(
        "/api/analysis/analyze",
        headers=auth_headers,
        json={"resume_id": resume_id, "job_title": "Python Engineer", "description": SAMPLE_JD},
    )

    msg = client.post(
        "/api/chat/message",
        headers=auth_headers,
        json={"message": "Why is my match score low?"},
    )
    assert msg.status_code == 201
    data = msg.json()
    assert data["assistant_message"]["source_type"] == "rule_based_fallback"
    assert "Python Engineer" in data["assistant_message"]["message"]

    # History visible to owner, isolated from second user
    alice_hist = client.get("/api/chat/history", headers=auth_headers).json()
    bob_hist = client.get("/api/chat/history", headers=second_user_headers).json()
    assert len(alice_hist) == 2
    assert len(bob_hist) == 0

    # Clear history
    assert client.delete("/api/chat/history", headers=auth_headers).status_code == 200
    assert len(client.get("/api/chat/history", headers=auth_headers).json()) == 0
