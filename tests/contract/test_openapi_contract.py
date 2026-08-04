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
        "service_area",
        "customer",
        "created_at",
        "updated_at",
    }.issubset(ticket_schema["required"])

    assert ticket_schema["properties"]["service_area"] == {
        "$ref": "#/components/schemas/ServiceArea"
    }
    assert document["components"]["schemas"]["ServiceArea"]["enum"] == [
        "identity_access",
        "network_remote_work",
        "devices_peripherals",
        "collaboration_tools",
        "workplace_technology",
    ]


def test_ticket_queue_openapi_exposes_typed_service_area_filter(client):
    document = client.get("/openapi.json").json()
    parameters = document["paths"]["/api/tickets"]["get"]["parameters"]
    service_area_parameters = [
        parameter
        for parameter in parameters
        if parameter["name"] == "service_area" and parameter["in"] == "query"
    ]

    assert len(service_area_parameters) == 1
    service_area_schema = service_area_parameters[0]["schema"]
    assert service_area_schema["anyOf"][0] == {
        "$ref": "#/components/schemas/ServiceArea"
    }
