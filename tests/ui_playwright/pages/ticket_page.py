from playwright.sync_api import Page, expect


class TicketPage:
    def __init__(self, page: Page):
        self.page = page

    def update(self, status: str, priority: str) -> None:
        self.page.get_by_label("Status").select_option(status)
        self.page.get_by_label("Priority").select_option(priority)
        self.page.get_by_role("button", name="Update ticket", exact=True).click()
        expect(self.page.get_by_text("Ticket updated successfully.", exact=True)).to_be_visible()
