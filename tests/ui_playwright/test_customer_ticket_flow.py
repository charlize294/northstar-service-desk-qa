import pytest
from playwright.sync_api import expect

from tests.ui_playwright.pages.dashboard_page import DashboardPage
from tests.ui_playwright.pages.login_page import LoginPage

pytestmark = pytest.mark.ui


def test_customer_can_create_ticket(live_server_url, page):
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("customer@qafusion.demo")

    dashboard = DashboardPage(page)
    dashboard.create_ticket(
        "Printer offline",
        "The printer on floor four is unavailable to the whole team.",
        "high",
    )

    expect(page.get_by_text("Open", exact=True)).to_be_visible()
    expect(page.get_by_text("High", exact=True)).to_be_visible()
