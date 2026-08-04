import pytest
from playwright.sync_api import expect

from tests.ui_playwright.pages.login_page import LoginPage

pytestmark = pytest.mark.ui


def test_login_and_dashboard_expose_accessible_landmarks(live_server_url, page):
    login = LoginPage(page, live_server_url)
    login.open()
    expect(page.get_by_role("main")).to_be_visible()
    expect(page.get_by_label("Email address")).to_be_visible()
    expect(page.get_by_label("Password")).to_be_visible()

    login.sign_in("agent@qafusion.demo")

    expect(page.get_by_role("navigation", name="Primary navigation")).to_be_visible()
    expect(page.get_by_role("main")).to_be_visible()
    expect(page.get_by_role("heading", name="Service queue", exact=True)).to_be_visible()
