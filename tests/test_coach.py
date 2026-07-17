import pytest
from fastapi.testclient import TestClient

def test_get_coach_default(client, auth_headers):
    response = client.get("/api/v1/coach", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "overall_ai_score" in data
    assert "productivity_score" in data
    assert "focus_trend" in data
    assert "burnout_risk" in data
    assert "peak_focus_hours" in data
    assert "most_distracting_apps" in data
    assert "deep_work_duration_minutes" in data
    assert "saved_interruptions" in data
    assert "queue_efficiency" in data
    assert "ai_recommendations" in data

def test_get_coach_today(client, auth_headers):
    response = client.get("/api/v1/coach/today", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "overall_ai_score" in data

def test_get_coach_week(client, auth_headers):
    response = client.get("/api/v1/coach/week", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "overall_ai_score" in data

def test_get_coach_month(client, auth_headers):
    response = client.get("/api/v1/coach/month", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "overall_ai_score" in data
