"""Bug-catching / intentional failing TTACart tests (3 tests)."""
from __future__ import annotations

import pytest

from pages.ttacart_pages import CartCheckoutPage, InventoryPage, LoginPage


@pytest.mark.fail_case
def test_fail_problem_user_image_swap(login_page: LoginPage, inventory_page: InventoryPage):
    """Catches problem_user rendering wrong product SVG."""
    login_page.open()
    login_page.login("standard_user")
    std_svg = inventory_page.first_svg()
    inventory_page.logout()

    login_page.login("problem_user")
    assert inventory_page.first_svg() == std_svg


@pytest.mark.fail_case
def test_fail_problem_user_sort_broken(login_page: LoginPage, inventory_page: InventoryPage):
    """Catches problem_user ignoring Z-A sort."""
    login_page.open()
    login_page.login("problem_user")
    inventory_page.sort_by("za")
    names = inventory_page.item_names()
    assert names == sorted(names, reverse=True)


@pytest.mark.fail_case
def test_fail_empty_cart_allows_checkout(std_inventory: InventoryPage, cart_checkout_page: CartCheckoutPage):
    """Catches missing validation allowing checkout with an empty cart."""
    std_inventory.open_cart()
    assert cart_checkout_page.is_cart_empty()
    cart_checkout_page.proceed_to_checkout()
    assert "cart" in cart_checkout_page.page.url and "checkout" not in cart_checkout_page.page.url
