"""Flaky TTACart tests using error_user (30% dropped cart clicks) (3 tests)."""
from __future__ import annotations

import pytest

from pages.ttacart_pages import InventoryPage, LoginPage


@pytest.mark.flaky
def test_flaky_error_user_add_backpack(login_page: LoginPage, inventory_page: InventoryPage):
    login_page.open()
    login_page.login("error_user")
    inventory_page.add_to_cart("tta-practice-backpack")
    assert inventory_page.cart_count() == 1


@pytest.mark.flaky
def test_flaky_error_user_add_two_items(login_page: LoginPage, inventory_page: InventoryPage):
    login_page.open()
    login_page.login("error_user")
    inventory_page.add_to_cart("tta-practice-backpack")
    inventory_page.add_to_cart("tta-bike-light")
    assert inventory_page.cart_count() == 2


@pytest.mark.flaky
def test_flaky_error_user_toggle_cart(login_page: LoginPage, inventory_page: InventoryPage):
    login_page.open()
    login_page.login("error_user")
    inventory_page.add_to_cart("tta-practice-backpack")
    assert inventory_page.cart_count() == 1
    inventory_page.remove_from_cart("tta-practice-backpack")
    assert inventory_page.cart_count() == 0
