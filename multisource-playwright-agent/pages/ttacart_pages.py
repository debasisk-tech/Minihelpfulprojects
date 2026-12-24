"""Lightweight Page Object Model for TTACart (https://app.thetestingacademy.com/playwright/ttacart/)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

from playwright.sync_api import Page


class BaseTTAPage:
    def __init__(
        self,
        page: Page,
        base_url: str,
        screenshot_fn: Callable[[str], Path | None] | None = None,
    ) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/") + "/"
        self._shoot = screenshot_fn

    def goto(self, path: str = "") -> None:
        self.page.goto(f"{self.base_url}{path.lstrip('/')}", wait_until="domcontentloaded")

    def snap(self, label: str) -> None:
        if self._shoot:
            self._shoot(label)


class LoginPage(BaseTTAPage):
    def open(self) -> None:
        self.goto("index.html")

    def login(self, username: str, password: str = "tta_secret", expect_success: bool = True) -> None:
        if not expect_success:
            self.page.evaluate(
                "() => { document.getElementById('user-name').removeAttribute('required'); "
                "document.getElementById('password').removeAttribute('required'); }"
            )
        self.page.fill('[data-test="username"]', username)
        self.page.fill('[data-test="password"]', password)
        self.page.click('[data-test="login-button"]')
        if expect_success:
            self.page.wait_for_url(re.compile(r".*/inventory(\.html)?$"), timeout=10000)
        self.snap(f"login_{username}")

    def error_text(self) -> str:
        return self.page.locator('[data-test="error"]').inner_text().strip()


class InventoryPage(BaseTTAPage):
    def sort_by(self, value: str) -> None:
        self.page.select_option("#product-sort-container", value)
        self.snap(f"sort_{value}")

    def item_names(self) -> list[str]:
        return [t.strip() for t in self.page.locator('[data-test="inventory-item-name"]').all_inner_texts()]

    def item_prices(self) -> list[float]:
        return [float(p.strip().replace("$", "")) for p in self.page.locator('[data-test="inventory-item-price"]').all_inner_texts()]

    def add_to_cart(self, product_id: str) -> None:
        self.page.click(f'[data-test="add-to-cart-{product_id}"]')
        self.snap(f"add_{product_id}")

    def remove_from_cart(self, product_id: str) -> None:
        self.page.click(f'[data-test="remove-{product_id}"]')

    def cart_count(self) -> int:
        badge = self.page.locator('[data-test="shopping-cart-badge"]')
        return int(badge.inner_text().strip()) if badge.count() else 0

    def first_svg(self) -> str:
        return self.page.locator('[data-test="inventory-item"] .item-img').first.inner_html()

    def open_cart(self) -> None:
        self.page.click('[data-test="shopping-cart-link"]')
        self.page.wait_for_url(re.compile(r".*/cart(\.html)?$"))

    def logout(self) -> None:
        self.page.click('[data-test="open-menu"]')
        self.page.click('[data-test="logout-sidebar-link"]')
        self.page.wait_for_url(re.compile(r".*/ttacart/?(index\.html)?$"))


class CartCheckoutPage(BaseTTAPage):
    def is_cart_empty(self) -> bool:
        return self.page.locator('[data-test="cart-empty"]').is_visible()

    def proceed_to_checkout(self) -> None:
        self.page.click('[data-test="checkout"]')
        self.page.wait_for_url(re.compile(r".*/checkout-step-one(\.html)?$"))

    def fill_step_one(self, first: str, last: str, postal: str, bypass_required: bool = False) -> None:
        if bypass_required:
            self.page.evaluate(
                "() => { document.querySelectorAll('#checkout-form input').forEach(el => el.removeAttribute('required')); }"
            )
        self.page.fill("#first-name", first)
        self.page.fill("#last-name", last)
        self.page.fill("#postal-code", postal)
        self.page.click('[data-test="continue"]')
        self.snap("checkout_step_one")

    def step_one_error(self) -> str:
        return self.page.locator("#checkout-error").inner_text().strip()

    def totals(self) -> tuple[float, float, float]:
        self.page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
        sub = float(self.page.locator('[data-test="subtotal-label"]').inner_text().split("$")[-1])
        tax = float(self.page.locator('[data-test="tax-label"]').inner_text().split("$")[-1])
        tot = float(self.page.locator('[data-test="total-label"]').inner_text().split("$")[-1])
        self.snap("checkout_step_two")
        return sub, tax, tot

    def finish(self) -> None:
        self.page.click('[data-test="finish"]')
        self.page.wait_for_url(re.compile(r".*/checkout-complete(\.html)?$"))
        self.snap("checkout_complete")
