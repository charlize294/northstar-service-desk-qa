import pytest
from playwright.sync_api import expect

from tests.ui_playwright.pages.dashboard_page import DashboardPage
from tests.ui_playwright.pages.login_page import LoginPage
from tests.ui_playwright.pages.ticket_page import TicketPage

pytestmark = pytest.mark.ui


def test_agent_updates_ticket_status(live_server_url, page):
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("agent@qafusion.demo")
    dashboard = DashboardPage(page)
    dashboard.expect_ready()
    dashboard.open_ticket("Payroll portal access")

    TicketPage(page).update("in_progress", "high")

    expect(page.get_by_text("In Progress", exact=True)).to_be_visible()


def test_ticket_detail_uses_full_primary_grid_column(live_server_url, page):
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("agent@qafusion.demo")
    DashboardPage(page).open_ticket("Payroll portal access")

    grid = page.locator(".detail-grid").bounding_box()
    details = page.locator(".detail-surface").bounding_box()

    assert grid is not None and details is not None
    assert abs(details["x"] - grid["x"]) <= 2
    assert details["width"] >= grid["width"] * 0.6
