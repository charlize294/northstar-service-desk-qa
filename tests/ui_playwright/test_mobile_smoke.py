import pytest
from playwright.sync_api import expect

from tests.ui_playwright.pages.dashboard_page import DashboardPage
from tests.ui_playwright.pages.login_page import LoginPage

pytestmark = pytest.mark.ui


def test_mobile_queue_has_no_page_overflow(live_server_url, page):
    page.set_viewport_size({"width": 390, "height": 844})
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("agent@qafusion.demo")

    expect(page.locator(".mobile-bar")).to_be_visible()
    expect(page.locator(".sidebar")).to_be_hidden()
    DashboardPage(page).open_ticket("Payroll portal access")

    widths = page.evaluate(
        "({ viewport: window.innerWidth, document: document.documentElement.scrollWidth })"
    )
    grid = page.locator(".detail-grid").bounding_box()
    details = page.locator(".detail-surface").bounding_box()

    assert widths["document"] <= widths["viewport"]
    assert grid is not None and details is not None
    assert abs(details["x"] - grid["x"]) <= 2
    assert details["width"] >= grid["width"] - 4
