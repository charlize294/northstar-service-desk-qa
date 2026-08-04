from playwright.sync_api import Page, expect


class TicketPage:
    def __init__(self, page: Page):
        self.page = page

    def update(self, status: str, priority: str) -> None:
        self.page.get_by_label("Status").select_option(status)
        self.page.get_by_label("Business impact").select_option(priority)
        self.page.get_by_role("button", name="Update request", exact=True).click()
        expect(self.page.get_by_text("Request updated successfully.", exact=True)).to_be_visible()
