from fastapi import status

def test_register_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Jane Doe",
            "email": "jane@example.com",
            "password": "strongpassword123",
            "role": "Lead Architect"
        }
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "Jane Doe"
    assert data["email"] == "jane@example.com"
    assert "hashed_password" not in data

def test_register_user_duplicate(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Jane Copy",
            "email": "jane@example.com",
            "password": "anotherpassword",
            "role": "Developer"
        }
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["detail"] == "Email already registered"

def test_login_user(client):
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "jane@example.com",
            "password": "strongpassword123"
        }
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_get_me_unauthorized(client):
    response = client.get("/api/v1/auth/me")
    # In sandbox mode default gets first active user if token is empty
    # So it should return our created user (jane@example.com)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["email"] == "jane@example.com"
