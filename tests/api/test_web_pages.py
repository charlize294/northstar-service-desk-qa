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
    assert "Ticket queue" in dashboard.text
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
    assert "Open" in detail.text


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
    assert "In progress" in detail.text
    assert "High" in detail.text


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


def test_anonymous_dashboard_request_redirects_to_login(client):
    response = client.get("/dashboard", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"
