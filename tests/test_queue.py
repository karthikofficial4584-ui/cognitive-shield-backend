from fastapi import status

def test_queue_manual_release(client, auth_headers):
    # 1. Queue a notification
    response = client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Slack",
            "sender": "Alice",
            "title": "Discussion",
            "message": "Let's review the mock-ups",
            "urgency_score": 0.40,
            "focus_score": 85
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["decision"] == "QUEUE"

    # 2. Get active queue items to obtain ID
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert queue_resp.status_code == status.HTTP_200_OK
    items = queue_resp.json()
    assert len(items) >= 1
    target_id = items[0]["id"]

    # 3. Release item manually by ID
    release_resp = client.post(f"/api/v1/queue/release/{target_id}", headers=auth_headers)
    assert release_resp.status_code == status.HTTP_200_OK
    assert release_resp.json()["status"] == "Released"

    # 4. Check active queue is now empty
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 0

def test_queue_delete(client, auth_headers):
    # 1. Queue a notification
    response = client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Teams",
            "sender": "Bob",
            "title": "Meeting",
            "message": "Can you join the call?",
            "urgency_score": 0.45,
            "focus_score": 85
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED

    # 2. Get active queue to obtain ID
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    items = queue_resp.json()
    assert len(items) >= 1
    target_id = items[0]["id"]

    # 3. Delete item by ID
    delete_resp = client.delete(f"/api/v1/queue/{target_id}", headers=auth_headers)
    assert delete_resp.status_code == status.HTTP_200_OK

    # 4. Verify active queue is empty
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 0

def test_queue_statistics(client, auth_headers):
    # 1. Queue an item to generate active stats
    client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Email",
            "sender": "HR",
            "title": "Survey",
            "message": "Please fill out this quick survey",
            "urgency_score": 0.30,
            "focus_score": 90
        },
        headers=auth_headers
    )

    # 2. Query stats endpoint
    stats_resp = client.get("/api/v1/queue/stats", headers=auth_headers)
    assert stats_resp.status_code == status.HTTP_200_OK
    stats = stats_resp.json()
    
    assert "current_queue_size" in stats
    assert "avg_wait_time" in stats
    assert "longest_wait" in stats
    assert "released_today" in stats
    assert "saved_interruptions" in stats

    assert stats["current_queue_size"] >= 1
    assert stats["saved_interruptions"] >= 1

    # Cleanup the queue
    client.delete("/api/v1/queue", headers=auth_headers)

def test_queue_auto_release_on_focus_decay(client, auth_headers):
    # 1. Ensure queue is empty first
    client.delete("/api/v1/queue", headers=auth_headers)

    # 2. Queue an item under high focus
    client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Slack",
            "sender": "CEO",
            "title": "Update",
            "message": "Need status quick",
            "urgency_score": 0.50,
            "focus_score": 85
        },
        headers=auth_headers
    )

    # Verify item is in queue
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 1

    # 3. Simulate focus score decay below threshold (threshold is 75 by default)
    # Calculate next score with low velocity (e.g. 10.0) from a starting score of 76
    # FS_new = 76 * exp(-0.15) + (1 - exp(-0.15)) * 10 = 76 * 0.8607 + 0.1393 * 10 = 65.4 + 1.4 = 66.8 => 67 (< 75)
    calc_resp = client.post(
        "/api/v1/focus/calculate?velocity=10.0&prev_score=76",
        headers=auth_headers
    )
    assert calc_resp.status_code == status.HTTP_200_OK
    assert calc_resp.json()["focus_score"] < 75

    # 4. Verify queue has been auto-released
    queue_resp = client.get("/api/v1/queue", headers=auth_headers)
    assert len(queue_resp.json()) == 0
