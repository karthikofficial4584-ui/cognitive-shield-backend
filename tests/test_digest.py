from fastapi import status

def test_ai_notification_digest_flow(client, auth_headers):
    # 1. Ensure queue starts empty
    client.delete("/api/v1/queue", headers=auth_headers)

    # 2. Attempt to generate digest on empty queue -> HTTP 201 (fallback)
    gen_empty_resp = client.post("/api/v1/digest/generate", headers=auth_headers)
    assert gen_empty_resp.status_code == status.HTTP_201_CREATED
    assert "No meaningful activity" in gen_empty_resp.json()["summary"]

    # 3. Intercept multiple notifications to fill the queue (under high focus score 85)
    # Slack Alice (Urgency 0.40) -> QUEUE
    client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Slack",
            "sender": "Alice",
            "title": "Lunch?",
            "message": "Are we eating?",
            "urgency_score": 0.40,
            "focus_score": 85
        },
        headers=auth_headers
    )
    # Teams Bob (Urgency 0.30) -> QUEUE
    client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Teams",
            "sender": "Bob",
            "title": "Quick sync",
            "message": "Got 5 mins?",
            "urgency_score": 0.30,
            "focus_score": 85
        },
        headers=auth_headers
    )
    # Slack Manager (Urgency 0.70) -> QUEUE
    client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Slack",
            "sender": "Manager",
            "title": "Task deadline",
            "message": "Please update Jira",
            "urgency_score": 0.70,
            "focus_score": 85
        },
        headers=auth_headers
    )

    # Verify queue count is 3
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 3

    # 4. Generate AI Notification Digest
    gen_resp = client.post("/api/v1/digest/generate", headers=auth_headers)
    assert gen_resp.status_code == status.HTTP_201_CREATED
    digest = gen_resp.json()

    assert "summary" in digest
    assert digest["notification_count"] == 3
    assert digest["highest_urgency"] == 0.70
    assert digest["time_saved_minutes"] == 6  # 3 items * 2 mins
    assert digest["app_grouping"] == {"Slack": 2, "Teams": 1}
    assert "Jira" in digest["summary"] or "Manager" in digest["summary"]

    # 5. Fetch latest digest
    latest_resp = client.get("/api/v1/digest/latest", headers=auth_headers)
    assert latest_resp.status_code == status.HTTP_200_OK
    assert latest_resp.json()["id"] == digest["id"]

    # 6. Fetch digest history
    history_resp = client.get("/api/v1/digest/history", headers=auth_headers)
    assert history_resp.status_code == status.HTTP_200_OK
    assert len(history_resp.json()) >= 1
    assert history_resp.json()[0]["id"] == digest["id"]

    # 7. Check that queue has been successfully flushed/released
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 0
