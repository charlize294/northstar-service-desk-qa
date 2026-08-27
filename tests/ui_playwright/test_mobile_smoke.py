import pytest
from playwright.sync_api import expect

from tests.ui_playwright.pages.dashboard_page import DashboardPage
from tests.ui_playwright.pages.login_page import LoginPage

pytestmark = pytest.mark.ui


def test_mobile_request_workflow_has_no_page_overflow(live_server_url, page):
    page.set_viewport_size({"width": 390, "height": 844})
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("customer@qafusion.demo")

    dashboard = DashboardPage(page)
    dashboard.expect_ready()

    widths = page.evaluate(
        "({ viewport: window.innerWidth, document: document.documentElement.scrollWidth })"
    )
    assert widths["document"] <= widths["viewport"]

    dashboard.open_ticket("Payroll portal access")
    widths = page.evaluate(
        "({ viewport: window.innerWidth, document: document.documentElement.scrollWidth })"
    )
    assert widths["document"] <= widths["viewport"]

    page.get_by_role("main").get_by_role("link", name="Service queue").click()
    dashboard.open_new_request()
    expect(
        page.get_by_role("heading", name="Create a support request", exact=True)
    ).to_be_visible()
    widths = page.evaluate(
        "({ viewport: window.innerWidth, document: document.documentElement.scrollWidth })"
    )
    assert widths["document"] <= widths["viewport"]
