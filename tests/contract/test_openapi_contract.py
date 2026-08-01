def test_openapi_exposes_portfolio_endpoints_and_bearer_security(client):
    document = client.get("/openapi.json").json()

    assert {
        "/api/health",
        "/api/auth/token",
        "/api/tickets",
        "/api/tickets/{ticket_id}",
        "/api/tickets/{ticket_id}/assign",
        "/api/admin/users",
    }.issubset(document["paths"])
    bearer = document["components"]["securitySchemes"]["HTTPBearer"]
    assert bearer == {"type": "http", "scheme": "bearer"}


def test_ticket_schema_marks_core_business_fields_required(client):
    document = client.get("/openapi.json").json()
    ticket_schema = document["components"]["schemas"]["TicketRead"]

    assert {
        "id",
        "title",
        "description",
        "status",
        "priority",
        "customer",
        "created_at",
        "updated_at",
    }.issubset(ticket_schema["required"])
