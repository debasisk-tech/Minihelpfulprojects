"""Page Object for TTACart Inventory & Product Detail pages."""
from __future__ import annotations

import re

from pages.base_page import BasePage


class InventoryPage(BasePage):
    """Encapsulates product grid, sorting, cart badge, side menu, and item detail view."""

    SORT_SELECT = "#product-sort-container"
    ITEM_CARDS = '[data-test="inventory-item"]'
    ITEM_NAMES = '[data-test="inventory-item-name"]'
    ITEM_PRICES = '[data-test="inventory-item-price"]'
    ITEM_DESCS = '[data-test="inventory-item-desc"]'
    CART_LINK = '[data-test="shopping-cart-link"]'
    CART_BADGE = '[data-test="shopping-cart-badge"]'
    MENU_OPEN = '[data-test="open-menu"]'
    MENU_CLOSE = '[data-test="close-menu"]'
    SIDE_MENU = '[data-test="side-menu"]'
    LOGOUT_LINK = '[data-test="logout-sidebar-link"]'
    RESET_LINK = '[data-test="reset-sidebar-link"]'
    ALL_ITEMS_LINK = '[data-test="inventory-sidebar-link"]'
    FOOTER = '[data-test="footer"]'

    def open(self) -> float:
        return self.goto("inventory.html")

    def open_item_detail(self, product_id: str) -> float:
        return self.goto(f"inventory-item.html?id={product_id}")

    def sort_by(self, value: str) -> None:
        self.page.select_option(self.SORT_SELECT, value)
        self.step_screenshot(f"sorted_{value}")

    def get_item_names(self) -> list[str]:
        return [t.strip() for t in self.page.locator(self.ITEM_NAMES).all_inner_texts()]

    def get_item_prices(self) -> list[float]:
        raw = self.page.locator(self.ITEM_PRICES).all_inner_texts()
        return [float(p.strip().replace("$", "")) for p in raw]

    def add_to_cart(self, product_id: str) -> None:
        self.page.click(f'[data-test="add-to-cart-{product_id}"]')
        self.step_screenshot(f"added_{product_id}")

    def remove_from_cart(self, product_id: str) -> None:
        self.page.click(f'[data-test="remove-{product_id}"]')
        self.step_screenshot(f"removed_{product_id}")

    def get_cart_count(self) -> int:
        badge = self.page.locator(self.CART_BADGE)
        if badge.count() == 0:
            return 0
        return int(badge.inner_text().strip())

    def get_card_svg_markup(self, index: int = 0) -> str:
        return self.page.locator(f'{self.ITEM_CARDS} .item-img').nth(index).inner_html()

    def open_cart(self) -> None:
        self.page.click(self.CART_LINK)
        self.page.wait_for_url(re.compile(r".*/cart(\.html)?$"))

    def open_menu(self) -> None:
        self.page.click(self.MENU_OPEN)
        self.page.locator(f"{self.SIDE_MENU}.is-open").wait_for(state="visible")

    def close_menu(self) -> None:
        self.page.click(self.MENU_CLOSE)

    def logout(self) -> None:
        self.open_menu()
        self.page.click(self.LOGOUT_LINK)
        self.page.wait_for_url(re.compile(r".*/ttacart/?(index\.html)?$"))

    def reset_app_state(self) -> None:
        self.open_menu()
        self.page.click(self.RESET_LINK)
        self.step_screenshot("after_reset_app_state")
