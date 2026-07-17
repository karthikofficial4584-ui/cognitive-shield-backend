from fastapi import status

def test_intercept_critical_notification(client, auth_headers):
    response = client.post(
        "/api/v1/notifications/intercept",
        json={
            "sender": "PagerDuty",
            "app_name": "PagerDuty",
            "title": "Production Server Down",
            "message": "Node 3 failed health checks",
            "urgency_score": 0.95,
            "focus_score_at_arrival": 88,
            "status": "Blocked" # Will be calculated/overwritten
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["status"] == "Critical"
    assert "exceeds the 0.85 critical threshold" in data["decision_text"]

def test_intercept_queued_notification(client, auth_headers):
    # Medium urgency during high focus -> Queued
    response = client.post(
        "/api/v1/notifications/intercept",
        json={
            "sender": "Microsoft Teams",
            "app_name": "Teams",
            "title": "CEO request status",
            "message": "Urgently need Board report",
            "urgency_score": 0.65,
            "focus_score_at_arrival": 88,
            "status": "Blocked"
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    # Mapped logically to Blocked logs, but routed into Queue Manager!
    assert data["status"] == "Blocked"
    assert "Queued to buffer because user was focused" in data["decision_text"]

    # Verify item is active in the Queue
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert queue_resp.status_code == status.HTTP_200_OK
    queue_items = queue_resp.json()
    assert len(queue_items) == 1
    assert queue_items[0]["sender"] == "Microsoft Teams"
    assert queue_items[0]["status"] == "Queued"

def test_intercept_blocked_notification(client, auth_headers):
    # Low urgency during high focus -> Blocked (not queued)
    response = client.post(
        "/api/v1/notifications/intercept",
        json={
            "sender": "Slack",
            "app_name": "Slack",
            "title": "Taco Lunch?",
            "message": "Hey grab tacos at 12:15?",
            "urgency_score": 0.12,
            "focus_score_at_arrival": 88,
            "status": "Blocked"
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["status"] == "Blocked"
    assert "incoming Urgency Score was only 0.12" in data["decision_text"]

    # Verify queue count remains 1 (tacos are just logged blocked, not queued)
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 1

def test_release_queue_item(client, auth_headers):
    # Release top
    response = client.post("/api/v1/queue/release-top", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "Released"

    # Queue list should now be empty
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 0

def test_new_notification_decision_engine(client, auth_headers):
    # Test QUEUE case: Focus Score >= 75 and Urgency < 0.85
    response = client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Slack",
            "sender": "Alice",
            "title": "Ping",
            "message": "Are you there?",
            "urgency_score": 0.50,
            "focus_score": 80
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["decision"] == "QUEUE"
    assert data["queue_status"] == "Queued"
    assert data["current_focus"] == 80
    assert data["urgency"] == 0.50

    # Test ALLOW case: Focus Score < 75 or Urgency >= 0.85
    response = client.post(
        "/api/v1/notifications",
        json={
            "app_name": "PagerDuty",
            "sender": "System",
            "title": "Alert",
            "message": "CPU load high",
            "urgency_score": 0.90,
            "focus_score": 80
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["decision"] == "ALLOW"
    assert data["queue_status"] == "None"

    # Test GET /notifications
    get_resp = client.get("/api/v1/notifications", headers=auth_headers)
    assert get_resp.status_code == status.HTTP_200_OK
    logs = get_resp.json()
    assert len(logs) >= 2
    assert logs[0]["decision"] in ["QUEUE", "ALLOW"]

    # Test GET /notifications/history
    history_resp = client.get("/api/v1/notifications/history", headers=auth_headers)
    assert history_resp.status_code == status.HTTP_200_OK
    assert len(history_resp.json()) >= 2
