import re

from playwright.sync_api import Page, expect


class DashboardPage:
    def __init__(self, page: Page):
        self.page = page

    def expect_ready(self) -> None:
        expect(self.page).to_have_title("Service queue · Northstar Internal Services")
        expect(self.page.get_by_role("heading", name="Service queue", exact=True)).to_be_visible()
        expect(self.page.get_by_role("table")).to_be_visible()

    def open_ticket(self, title: str) -> None:
        self.page.get_by_role("link", name=title).click()
        expect(self.page.get_by_role("heading", name=title, exact=True)).to_be_visible()

    def open_new_request(self) -> None:
        self.page.get_by_role("main").get_by_role(
            "link", name="New request", exact=True
        ).click()

    def create_request(
        self,
        summary: str,
        help_needed: str,
        service_area: str,
        business_impact: str,
    ) -> None:
        self.open_new_request()
        self.page.get_by_label("Request summary").fill(summary)
        self.page.get_by_label("What do you need help with?").fill(help_needed)
        self.page.get_by_label("Service area").select_option(service_area)
        self.page.get_by_label("Business impact").select_option(business_impact)
        self.page.get_by_role("button", name="Submit request", exact=True).click()
        expect(self.page.get_by_role("heading", name=summary, exact=True)).to_be_visible()

    def filter_by_service_area(self, service_area: str) -> None:
        self.page.get_by_label("Service area").select_option(service_area)
        self.page.get_by_role("button", name="Apply filters", exact=True).click()
        expect(self.page).to_have_url(re.compile(f"[?&]service_area={service_area}(?:&|$)"))
        expect(self.page.get_by_label("Service area")).to_have_value(service_area)
