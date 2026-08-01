from playwright.sync_api import Page, expect


class DashboardPage:
    def __init__(self, page: Page):
        self.page = page

    def expect_ready(self) -> None:
        expect(self.page.get_by_role("heading", name="Ticket queue", exact=True)).to_be_visible()
        expect(self.page.get_by_role("table")).to_be_visible()

    def open_ticket(self, title: str) -> None:
        self.page.get_by_role("link", name=title).click()
        expect(self.page.get_by_role("heading", name=title, exact=True)).to_be_visible()

    def create_ticket(self, title: str, description: str, priority: str) -> None:
        self.page.get_by_role("main").get_by_role(
            "link", name="New ticket", exact=True
        ).click()
        self.page.get_by_label("Title").fill(title)
        self.page.get_by_label("Description").fill(description)
        self.page.get_by_label("Priority").select_option(priority)
        self.page.get_by_role("button", name="Create ticket", exact=True).click()
        expect(self.page.get_by_role("heading", name=title, exact=True)).to_be_visible()
