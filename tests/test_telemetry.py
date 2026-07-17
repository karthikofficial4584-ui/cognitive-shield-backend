from fastapi import status

def test_post_telemetry(client, auth_headers):
    response = client.post(
        "/api/v1/telemetry",
        json={
            "typing_speed": 75,
            "code_changes": 45,
            "window_consistency": 90,
            "mouse_activity": 22,
            "active_window": "VS Code",
            "velocity": 0.0 # Will be computed
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["typing_speed"] == 75
    assert data["code_changes"] == 45
    # Velocity calculation verification:
    # V = (0.3 * (75/100) + 0.5 * (45/250) + 0.2 * (90/100)) * 100
    #   = (0.225 + 0.09 + 0.18) * 100 = 49.5
    assert data["velocity"] == 49.5

def test_get_telemetry_history(client, auth_headers):
    response = client.get("/api/v1/telemetry/history", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert len(response.json()) >= 1

def test_post_telemetry_validation(client, auth_headers):
    # Test negative typing speed
    response = client.post(
        "/api/v1/telemetry",
        json={
            "typing_speed": -10,
            "code_changes": 45,
            "window_consistency": 90,
            "mouse_activity": 22,
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Typing speed cannot be negative" in response.json()["detail"]

    # Test window consistency > 100
    response = client.post(
        "/api/v1/telemetry",
        json={
            "typing_speed": 75,
            "code_changes": 45,
            "window_consistency": 120,
            "mouse_activity": 22,
        },
        headers=auth_headers
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Window consistency must be between 0 and 100" in response.json()["detail"]
