import pytest
from playwright.sync_api import expect

from tests.ui_playwright.pages.dashboard_page import DashboardPage
from tests.ui_playwright.pages.login_page import LoginPage

pytestmark = pytest.mark.ui


def test_customer_can_submit_a_categorized_request(live_server_url, page):
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("customer@qafusion.demo")

    dashboard = DashboardPage(page)
    dashboard.create_request(
        summary="Desk display is unavailable",
        help_needed=(
            "The shared display in the reception area has no signal during visitor check-in."
        ),
        service_area="workplace_technology",
        business_impact="high",
    )

    expect(page.get_by_text("Workplace Technology", exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name="Activity", exact=True)).to_be_visible()
    expect(page.get_by_text("Demo target", exact=True)).to_be_visible()
    expect(page.get_by_text("Open", exact=True)).to_be_visible()
    expect(page.get_by_text("High", exact=True)).to_be_visible()
