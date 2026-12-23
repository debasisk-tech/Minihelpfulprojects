"""Page Object for TTACart Login page (index.html)."""
from __future__ import annotations

import re
import time

from pages.base_page import BasePage


class LoginPage(BasePage):
    """Encapsulates TTACart login form, hints, and error banner."""

    USERNAME_INPUT = '[data-test="username"]'
    PASSWORD_INPUT = '[data-test="password"]'
    LOGIN_BUTTON = '[data-test="login-button"]'
    ERROR_BANNER = '[data-test="error"]'
    CREDENTIALS_HINT = '[data-test="login-credentials"]'

    def open(self) -> float:
        return self.goto("index.html")

    def login(self, username: str, password: str = "tta_secret", wait_for_inventory: bool = True) -> float:
        """Fill credentials, submit, and return login transition time in ms."""
        self.page.fill(self.USERNAME_INPUT, username)
        self.page.fill(self.PASSWORD_INPUT, password)
        self.step_screenshot(f"login_filled_{username or 'empty'}")
        t0 = time.perf_counter()
        self.page.click(self.LOGIN_BUTTON)
        if wait_for_inventory:
            self.page.wait_for_url(re.compile(r".*/inventory(\.html)?$"), timeout=10000)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        self.step_screenshot(f"after_login_{username or 'empty'}")
        return elapsed_ms

    def submit_raw(self, username: str, password: str) -> None:
        """Submit login without expecting redirect (for negative/validation tests)."""
        self.page.evaluate(
            "() => { document.getElementById('user-name').removeAttribute('required'); "
            "document.getElementById('password').removeAttribute('required'); }"
        )
        self.page.fill(self.USERNAME_INPUT, username)
        self.page.fill(self.PASSWORD_INPUT, password)
        self.page.click(self.LOGIN_BUTTON)
        self.step_screenshot(f"login_error_{username or 'empty'}")

    def get_error_text(self) -> str:
        return self.page.locator(self.ERROR_BANNER).inner_text().strip()

    def is_error_visible(self) -> bool:
        return self.page.locator(self.ERROR_BANNER).is_visible()
