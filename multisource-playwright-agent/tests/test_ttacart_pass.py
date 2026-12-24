"""Passing TTACart functional tests (9 tests)."""
from __future__ import annotations

import re

import pytest

from pages.ttacart_pages import CartCheckoutPage, InventoryPage, LoginPage


@pytest.mark.pass_case
def test_auth_standard_login(login_page: LoginPage):
    login_page.open()
    login_page.login("standard_user")
    assert "inventory" in login_page.page.url


@pytest.mark.pass_case
def test_auth_locked_out_user(login_page: LoginPage):
    login_page.open()
    login_page.login("locked_out_user", expect_success=False)
    assert "locked out" in login_page.error_text().lower()


@pytest.mark.pass_case
def test_auth_logout_redirect(std_inventory: InventoryPage):
    std_inventory.logout()
    assert "inventory" not in std_inventory.page.url


@pytest.mark.pass_case
def test_inv_six_products_visible(std_inventory: InventoryPage):
    names = std_inventory.item_names()
    assert len(names) == 6
    assert "TTA Practice Backpack" in names


@pytest.mark.pass_case
def test_inv_sort_price_low_to_high(std_inventory: InventoryPage):
    std_inventory.sort_by("lohi")
    prices = std_inventory.item_prices()
    assert prices == sorted(prices)


@pytest.mark.pass_case
def test_inv_add_and_remove_badge(std_inventory: InventoryPage):
    std_inventory.add_to_cart("tta-practice-backpack")
    assert std_inventory.cart_count() == 1
    std_inventory.remove_from_cart("tta-practice-backpack")
    assert std_inventory.cart_count() == 0


@pytest.mark.pass_case
def test_cart_checkout_validation(std_inventory: InventoryPage, cart_checkout_page: CartCheckoutPage):
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    cart_checkout_page.proceed_to_checkout()
    cart_checkout_page.fill_step_one("", "Tester", "560001", bypass_required=True)
    assert "First Name is required" in cart_checkout_page.step_one_error()


@pytest.mark.pass_case
def test_checkout_8_percent_tax_total(std_inventory: InventoryPage, cart_checkout_page: CartCheckoutPage):
    std_inventory.add_to_cart("tta-practice-backpack")  # $29.99
    std_inventory.add_to_cart("tta-bike-light")         # $9.99
    std_inventory.open_cart()
    cart_checkout_page.proceed_to_checkout()
    cart_checkout_page.fill_step_one("Debasis", "Tester", "560001")
    sub, tax, tot = cart_checkout_page.totals()
    assert sub == pytest.approx(39.98, abs=0.01)
    assert tax == pytest.approx(3.20, abs=0.01)
    assert tot == pytest.approx(43.18, abs=0.01)


@pytest.mark.pass_case
def test_checkout_complete_clears_cart(std_inventory: InventoryPage, cart_checkout_page: CartCheckoutPage):
    std_inventory.add_to_cart("tta-junior-tester-onesie")
    std_inventory.open_cart()
    cart_checkout_page.proceed_to_checkout()
    cart_checkout_page.fill_step_one("Debasis", "Tester", "560001")
    cart_checkout_page.totals()
    cart_checkout_page.finish()
    cart_checkout_page.goto("cart.html")
    assert cart_checkout_page.is_cart_empty()
