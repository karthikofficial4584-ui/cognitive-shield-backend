from fastapi import status

def test_get_analytics_endpoints(client, auth_headers):
    # 1. Test custom date range GET /analytics
    response = client.get("/api/v1/analytics", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    assert "average_focus_score" in data
    assert "deep_focus_minutes" in data
    assert "focus_distribution" in data
    assert "productivity_score" in data
    assert "notifications_allowed" in data
    assert "notifications_queued" in data
    assert "notifications_released" in data
    assert "critical_alerts" in data
    assert "saved_interruptions" in data
    assert "average_queue_wait_time" in data
    assert "longest_queue_wait" in data
    assert "total_coding_sessions" in data
    assert "focus_history" in data

    # 2. Test GET /analytics/today
    response = client.get("/api/v1/analytics/today", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert "average_focus_score" in response.json()

    # 3. Test GET /analytics/week
    response = client.get("/api/v1/analytics/week", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert "productivity_score" in response.json()

    # 4. Test GET /analytics/month
    response = client.get("/api/v1/analytics/month", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert "focus_distribution" in response.json()
