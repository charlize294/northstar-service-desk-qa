def test_health_endpoint_describes_demo_service(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "Northstar Internal Services",
        "environment": "test",
    }


def test_valid_credentials_return_bearer_token_and_safe_user(client):
    response = client.post(
        "/api/auth/token",
        json={"email": "agent@qafusion.demo", "password": "Demo123!"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"] == {
        "id": body["user"]["id"],
        "email": "agent@qafusion.demo",
        "name": "Agent Demo",
        "role": "agent",
    }
    assert "password" not in body["user"]


def test_invalid_credentials_return_generic_401(client):
    response = client.post(
        "/api/auth/token",
        json={"email": "agent@qafusion.demo", "password": "wrong"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"
