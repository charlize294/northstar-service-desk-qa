def test_customer_cannot_create_users(client, customer_headers):
    response = client.post(
        "/api/admin/users",
        headers=customer_headers,
        json={
            "email": "blocked@qafusion.demo",
            "name": "Blocked User",
            "role": "agent",
            "password": "Demo123!",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Administrator role required"


def test_duplicate_user_email_returns_conflict(client, admin_headers):
    response = client.post(
        "/api/admin/users",
        headers=admin_headers,
        json={
            "email": " AGENT@QAFUSION.DEMO ",
            "name": "Other User",
            "role": "agent",
            "password": "Demo123!",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "A user with that email already exists"


def test_customer_cannot_update_ticket_status(client, customer_headers, seeded_ticket):
    response = client.patch(
        f"/api/tickets/{seeded_ticket.id}",
        headers=customer_headers,
        json={"status": "resolved"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Agent or Admin role required"


def test_missing_token_returns_401(client):
    response = client.get("/api/tickets")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"
