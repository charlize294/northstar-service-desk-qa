from bs4 import BeautifulSoup


def sign_in(client, email: str):
    return client.post(
        "/login",
        data={"email": email, "password": "Demo123!"},
        follow_redirects=False,
    )


def test_login_page_has_accessible_fields_demo_accounts_and_mobile_metadata(client):
    response = client.get("/login")

    assert response.status_code == 200
    page = BeautifulSoup(response.text, "html.parser")
    assert page.find("meta", attrs={"name": "viewport"})["content"] == (
        "width=device-width, initial-scale=1"
    )
    assert page.find("label", attrs={"for": "email"}).get_text(strip=True) == (
        "Email address"
    )
    assert page.find("label", attrs={"for": "password"}).get_text(strip=True) == (
        "Password"
    )
    assert "customer@qafusion.demo" in response.text
    assert "agent@qafusion.demo" in response.text
    assert "admin@qafusion.demo" in response.text


def test_agent_sign_in_redirects_to_role_aware_ticket_queue(client):
    response = sign_in(client, "agent@qafusion.demo")

    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"
    assert response.cookies.get("qafusion_session")

    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert "Service queue" in dashboard.text
    assert "Payroll portal access" in dashboard.text
    assert "User management" not in dashboard.text
    assert "API docs" in dashboard.text


def test_admin_navigation_includes_user_management(client):
    sign_in(client, "admin@qafusion.demo")

    dashboard = client.get("/dashboard")

    assert dashboard.status_code == 200
    assert "User management" in dashboard.text
    assert 'href="/admin/users"' in dashboard.text


def test_invalid_login_renders_generic_error_without_session_cookie(client):
    response = client.post(
        "/login",
        data={"email": "agent@qafusion.demo", "password": "wrong"},
    )

    assert response.status_code == 401
    assert "Invalid email or password" in response.text
    page = BeautifulSoup(response.text, "html.parser")
    assert page.find("input", attrs={"name": "email"})["value"] == (
        "agent@qafusion.demo"
    )
    assert not response.cookies.get("qafusion_session")


def test_customer_creates_ticket_through_web_form(client):
    sign_in(client, "customer@qafusion.demo")

    response = client.post(
        "/tickets/new",
        data={
            "title": "Laptop camera unavailable",
            "description": "The built-in camera is missing from all meeting applications.",
            "priority": "medium",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"].startswith("/tickets/")
    detail = client.get(response.headers["location"])
    assert detail.status_code == 200
    assert "Laptop camera unavailable" in detail.text
    assert "Identity and Access" in detail.text
    assert "Open" in detail.text


def test_customer_request_form_defaults_and_forwards_service_area(client):
    sign_in(client, "customer@qafusion.demo")

    form = client.get("/tickets/new")

    assert form.status_code == 200
    page = BeautifulSoup(form.text, "html.parser")
    selected_area = page.select_one("select[name='service_area'] option[selected]")
    assert selected_area is not None
    assert selected_area["value"] == "identity_access"

    response = client.post(
        "/tickets/new",
        data={
            "title": "Reception display needs attention",
            "description": "The shared reception display is unavailable during visitor check-in.",
            "priority": "high",
            "service_area": "workplace_technology",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    detail = client.get(response.headers["location"])
    assert detail.status_code == 200
    assert "Workplace Technology" in detail.text


def test_agent_dashboard_preserves_a_valid_service_area_filter(client):
    sign_in(client, "agent@qafusion.demo")

    dashboard = client.get("/dashboard?service_area=network_remote_work")

    assert dashboard.status_code == 200
    page = BeautifulSoup(dashboard.text, "html.parser")
    selected_area = page.select_one("select[name='service_area'] option[selected]")
    assert selected_area is not None
    assert selected_area["value"] == "network_remote_work"
    assert "VPN disconnects during calls" in dashboard.text
    assert "Payroll portal access" not in dashboard.text


def test_agent_updates_ticket_through_web_form(client, seeded_ticket):
    sign_in(client, "agent@qafusion.demo")

    response = client.post(
        f"/tickets/{seeded_ticket.id}/update",
        data={"status": "in_progress", "priority": "high"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    detail = client.get(response.headers["location"])
    assert detail.status_code == 200
    assert "Request updated successfully." in detail.text
    assert "In progress" in detail.text
    assert "High" in detail.text


def test_ticket_detail_renders_actual_ticket_context_and_activity(client):
    sign_in(client, "customer@qafusion.demo")

    detail = client.get("/tickets/1")

    assert detail.status_code == 200
    page = BeautifulSoup(detail.text, "html.parser")
    labels = {label.get_text(" ", strip=True) for label in page.select(".detail-list dt")}
    assert {
        "Requester",
        "Owner",
        "Service area",
        "Business impact",
        "Demo target",
    } <= labels
    assert "Identity and Access" in detail.text
    assert "High" in detail.text
    assert "Demo target" in detail.text
    assert page.find("h2", string="Activity")
    assert "Customer Demo submitted the request." in detail.text
    timestamps = page.select("time[datetime]")
    assert timestamps
    assert all(timestamp["datetime"].endswith("+00:00") for timestamp in timestamps)


def test_admin_creates_demo_user_through_web_form(client):
    sign_in(client, "admin@qafusion.demo")

    response = client.post(
        "/admin/users",
        data={
            "name": "Recruiter Demo",
            "email": "recruiter@qafusion.demo",
            "role": "customer",
            "password": "Demo123!",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/admin/users?created=1"
    login = sign_in(client, "recruiter@qafusion.demo")
    assert login.status_code == 303


def test_admin_duplicate_user_form_preserves_context_and_shows_error(client):
    sign_in(client, "admin@qafusion.demo")

    response = client.post(
        "/admin/users",
        data={
            "name": "Other User",
            "email": " AGENT@QAFUSION.DEMO ",
            "role": "agent",
            "password": "Demo123!",
        },
    )

    assert response.status_code == 409
    assert "A user with that email already exists" in response.text
    page = BeautifulSoup(response.text, "html.parser")
    assert page.find("input", attrs={"name": "name"})["value"] == "Other User"
    assert page.find("input", attrs={"name": "email"})["value"] == " AGENT@QAFUSION.DEMO "
    assert page.find("option", attrs={"value": "agent", "selected": True})


def test_anonymous_dashboard_request_redirects_to_login(client):
    response = client.get("/dashboard", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_realtime_live_region_uses_request_terminology(client):
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert "liveRegion.textContent = `Request ${event.ticket_id}" in response.text
    assert "liveRegion.textContent = `Ticket ${event.ticket_id}" not in response.text


def test_realtime_browser_transport_exposes_no_query_credential(client):
    sign_in(client, "agent@qafusion.demo")

    dashboard = client.get("/dashboard")
    javascript = client.get("/static/app.js")

    assert dashboard.status_code == 200
    assert javascript.status_code == 200
    assert "data-ws-token" not in dashboard.text
    assert "?token=" not in dashboard.text
    assert "?token=" not in javascript.text
    assert "new WebSocket(`${protocol}://${window.location.host}/ws/tickets`)" in (
        javascript.text
    )


def test_realtime_browser_reconnects_only_after_transient_closes(client):
    javascript = client.get("/static/app.js")

    assert javascript.status_code == 200
    assert "new Set([1006, 1011, 1012, 1013, 1015])" in javascript.text
    assert "transientCloseCodes.has(event.code)" in javascript.text


def test_customer_pages_use_northstar_request_language_without_qa_meta_copy(client):
    login = client.get("/login")

    assert login.status_code == 200
    assert "Northstar Internal Services" in login.text
    assert "Sign in to Northstar Internal Services" in login.text
    assert "automated test suites" not in login.text
    assert "Quality engineering" not in login.text

    sign_in(client, "customer@qafusion.demo")
    form = client.get("/tickets/new")

    assert form.status_code == 200
    page = BeautifulSoup(form.text, "html.parser")
    assert page.find("h1", string="Create a support request")
    assert page.find("label", attrs={"for": "title"}).get_text(strip=True) == "Title"
    assert page.find("label", attrs={"for": "description"}).get_text(strip=True) == (
        "Description"
    )
    assert page.find("label", attrs={"for": "priority"}).get_text(strip=True) == (
        "Business impact"
    )
    assert page.find("button", string="Create request")


def test_request_detail_uses_requester_owner_and_update_request_labels(client):
    sign_in(client, "admin@qafusion.demo")

    detail = client.get("/tickets/1")

    assert detail.status_code == 200
    page = BeautifulSoup(detail.text, "html.parser")
    labels = {label.get_text(" ", strip=True) for label in page.select(".detail-list dt")}
    assert {"Requester", "Owner", "Business impact"} <= labels
    assert page.find("h2", string="Update request")
    assert page.find("button", string="Update request")
    assert page.find("h2", string="Assign owner")
    assert page.find("label", attrs={"for": "assignee_id"}).get_text(strip=True) == (
        "Owner"
    )
    assert page.find("button", string="Assign owner")


def test_admin_assignment_confirmation_uses_owner_terminology(client, seeded_ticket, agent_user):
    sign_in(client, "admin@qafusion.demo")

    response = client.post(
        f"/tickets/{seeded_ticket.id}/assign",
        data={"assignee_id": agent_user.id},
        follow_redirects=False,
    )

    assert response.status_code == 303
    detail = client.get(response.headers["location"])
    assert "Owner assigned successfully." in detail.text
    assert "Agent assigned successfully." not in detail.text
