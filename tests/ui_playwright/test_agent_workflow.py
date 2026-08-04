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


def test_agent_can_filter_the_queue_by_service_area(live_server_url, page):
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("agent@qafusion.demo")

    dashboard = DashboardPage(page)
    dashboard.expect_ready()
    dashboard.filter_by_service_area("network_remote_work")

    expect(page.get_by_role("link", name="VPN disconnects during calls")).to_be_visible()
    expect(page.get_by_role("link", name="Payroll portal access")).to_have_count(0)


def test_agent_queue_controls_fit_common_laptop_viewport(live_server_url, page):
    page.set_viewport_size({"width": 1024, "height": 768})
    login = LoginPage(page, live_server_url)
    login.open()
    login.sign_in("agent@qafusion.demo")

    DashboardPage(page).expect_ready()
    expect(page.get_by_role("heading", name="Current requests", exact=True)).to_be_visible()
    for label in ("Search requests", "Status", "Business impact", "Service area"):
        expect(page.get_by_label(label, exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Apply filters", exact=True)).to_be_visible()

    document_width = page.evaluate("document.documentElement.scrollWidth")
    viewport_width = page.evaluate("window.innerWidth")
    assert document_width <= viewport_width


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
