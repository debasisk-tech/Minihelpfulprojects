"""Page Object for TTACart Shopping Cart page (cart.html)."""
from __future__ import annotations

import re

from pages.base_page import BasePage


class CartPage(BasePage):
    """Encapsulates cart line items, empty state, and checkout navigation."""

    CART_ITEMS = '[data-test="inventory-item"]'
    ITEM_NAMES = '[data-test="inventory-item-name"]'
    EMPTY_MSG = '[data-test="cart-empty"]'
    CONTINUE_BTN = '[data-test="continue-shopping"]'
    CHECKOUT_BTN = '[data-test="checkout"]'

    def open(self) -> float:
        return self.goto("cart.html")

    def get_item_names(self) -> list[str]:
        return [t.strip() for t in self.page.locator(self.ITEM_NAMES).all_inner_texts()]

    def remove_item(self, product_id: str) -> None:
        self.page.click(f'[data-test="remove-{product_id}"]')
        self.step_screenshot(f"cart_removed_{product_id}")

    def is_empty(self) -> bool:
        return self.page.locator(self.EMPTY_MSG).is_visible()

    def proceed_to_checkout(self) -> None:
        self.step_screenshot("cart_before_checkout")
        self.page.click(self.CHECKOUT_BTN)
        self.page.wait_for_url(re.compile(r".*/checkout-step-one(\.html)?$"))

    def continue_shopping(self) -> None:
        self.page.click(self.CONTINUE_BTN)
        self.page.wait_for_url(re.compile(r".*/inventory(\.html)?$"))
