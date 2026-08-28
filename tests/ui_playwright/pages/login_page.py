from playwright.sync_api import Page, expect


class LoginPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def open(self) -> None:
        self.page.goto(f"{self.base_url}/login")
        expect(
            self.page.get_by_role("heading", name="Sign in to Northstar Internal Services")
        ).to_be_visible()

    def sign_in(self, email: str, password: str = "Demo123!") -> None:
        self.page.get_by_label("Email address").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Sign in", exact=True).click()
        expect(self.page).to_have_url(f"{self.base_url}/dashboard")
