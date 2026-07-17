from fastapi import status

def test_calculate_focus_score(client, auth_headers):
    response = client.post(
        "/api/v1/focus/calculate?velocity=85.0&prev_score=80",
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "focus_score" in data
    # exp(-0.15 * 1.0) = 0.8607
    # FS = 80 * 0.8607 + (1 - 0.8607) * 85 = 68.856 + 11.84 = 80.69 => 81
    assert data["focus_score"] == 81
    assert data["focus_state"] == "Deep Focus"

def test_get_focus_latest_and_history(client, auth_headers):
    # Fetch latest focus score
    response = client.get("/api/v1/focus/latest", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["focus_score"] == 81

    # Fetch history logs
    response = client.get("/api/v1/focus/history", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert len(response.json()) >= 1
