from datetime import date
from fastapi import status

def test_timeline_engine_flow(client, auth_headers):
    # 1. Clean/Reset Queue to start clean
    client.delete("/api/v1/queue", headers=auth_headers)

    # 2. Get initial timeline events (might be empty or contain auth events)
    timeline_resp = client.get("/api/v1/timeline", headers=auth_headers)
    assert timeline_resp.status_code == status.HTTP_200_OK
    initial_count = len(timeline_resp.json())

    # 3. Stream Telemetry to trigger Coding Started and Velocity Changed events
    # Ensure WPM and code_changes are > 0 to trigger "Coding Started"
    telemetry_resp = client.post(
        "/api/v1/telemetry",
        json={
            "typing_speed": 60,
            "code_changes": 40,
            "window_consistency": 90,
            "mouse_activity": 50,
            "active_window": "VSCode"
        },
        headers=auth_headers
    )
    assert telemetry_resp.status_code == status.HTTP_201_CREATED

    # 4. Trigger Focus calculation to log Focus Score Changed event
    # Retrieve focus score
    focus_resp = client.get("/api/v1/focus/latest", headers=auth_headers)
    assert focus_resp.status_code == status.HTTP_200_OK

    # 5. Receive Notification under high focus (Focus score is updated automatically by telemetry)
    # Post notification -> Queued
    notif_resp = client.post(
        "/api/v1/notifications",
        json={
            "app_name": "Slack",
            "sender": "Alice",
            "title": "Stand-up",
            "message": "Let's meet",
            "urgency_score": 0.40,
            "focus_score": 90
        },
        headers=auth_headers
    )
    assert notif_resp.status_code == status.HTTP_201_CREATED

    # 6. Verify GET /api/v1/timeline logs the events
    timeline_resp = client.get("/api/v1/timeline", headers=auth_headers)
    assert timeline_resp.status_code == status.HTTP_200_OK
    events = timeline_resp.json()
    assert len(events) > initial_count

    # Check for specific event types
    event_types = [e["event_type"] for e in events]
    assert "Velocity Changed" in event_types
    assert "Notification Received" in event_types
    assert "Notification Queued" in event_types

    # 7. Test today endpoint
    today_resp = client.get("/api/v1/timeline/today", headers=auth_headers)
    assert today_resp.status_code == status.HTTP_200_OK
    today_events = today_resp.json()
    assert len(today_events) > 0

    # 8. Test week endpoint
    week_resp = client.get("/api/v1/timeline/week", headers=auth_headers)
    assert week_resp.status_code == status.HTTP_200_OK
    week_events = week_resp.json()
    assert len(week_events) >= len(today_events)

    # 9. Test filtering by event type query parameter
    filtered_resp = client.get("/api/v1/timeline?event_type=Notification Queued", headers=auth_headers)
    assert filtered_resp.status_code == status.HTTP_200_OK
    filtered_events = filtered_resp.json()
    for e in filtered_events:
        assert e["event_type"] == "Notification Queued"

    # 10. Test filtering by invalid date format
    invalid_date_resp = client.get("/api/v1/timeline?event_date=invalid-date", headers=auth_headers)
    assert invalid_date_resp.status_code == status.HTTP_400_BAD_REQUEST

    # Test filtering by valid date format
    today_date = date.today().isoformat()
    valid_date_resp = client.get(f"/api/v1/timeline?event_date={today_date}", headers=auth_headers)
    assert valid_date_resp.status_code == status.HTTP_200_OK
