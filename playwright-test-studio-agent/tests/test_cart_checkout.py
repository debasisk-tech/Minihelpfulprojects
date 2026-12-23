"""Cart and Checkout workflow tests (16 tests: 13 pass, 3 fail)."""
from __future__ import annotations

import re

import pytest

from pages.cart_page import CartPage
from pages.checkout_page import CheckoutPage
from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage


@pytest.mark.cart
@pytest.mark.pass_case
def test_cart_empty_state_message(std_inventory: InventoryPage, cart_page: CartPage):
    std_inventory.open_cart()
    assert cart_page.is_empty()


@pytest.mark.cart
@pytest.mark.pass_case
def test_cart_displays_added_item_and_qty(std_inventory: InventoryPage, cart_page: CartPage):
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    assert cart_page.get_item_names() == ["TTA Practice Backpack"]
    assert cart_page.page.locator('[data-test="item-quantity"]').inner_text().strip() == "1"


@pytest.mark.cart
@pytest.mark.pass_case
def test_cart_remove_item_empties_cart(std_inventory: InventoryPage, cart_page: CartPage):
    std_inventory.add_to_cart("tta-bike-light")
    std_inventory.open_cart()
    cart_page.remove_item("tta-bike-light")
    assert cart_page.is_empty()


@pytest.mark.cart
@pytest.mark.pass_case
def test_cart_continue_shopping_returns_to_inventory(std_inventory: InventoryPage, cart_page: CartPage):
    std_inventory.open_cart()
    cart_page.continue_shopping()
    assert "inventory" in cart_page.page.url


@pytest.mark.cart
@pytest.mark.pass_case
def test_cart_persists_across_page_reload(std_inventory: InventoryPage, cart_page: CartPage):
    std_inventory.add_to_cart("tta-fleece-jacket")
    std_inventory.open_cart()
    cart_page.page.reload(wait_until="domcontentloaded")
    assert "TTA Fleece Jacket" in cart_page.get_item_names()


@pytest.mark.checkout
@pytest.mark.pass_case
def test_checkout_step1_empty_first_name_error(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("", "Tester", "560001", bypass_required=True)
    assert "First Name is required" in checkout_page.get_error_text()


@pytest.mark.checkout
@pytest.mark.pass_case
def test_checkout_step1_empty_last_name_error(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "", "560001", bypass_required=True)
    assert "Last Name is required" in checkout_page.get_error_text()


@pytest.mark.checkout
@pytest.mark.pass_case
def test_checkout_step1_empty_postal_code_error(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "", bypass_required=True)
    assert "Postal Code is required" in checkout_page.get_error_text()


@pytest.mark.checkout
@pytest.mark.pass_case
def test_checkout_step2_displays_payment_and_shipping(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "560001")
    checkout_page.page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
    assert "TTACard #31337" in checkout_page.page.locator(checkout_page.PAYMENT_INFO).inner_text()
    assert "Free TTA Express Delivery!" in checkout_page.page.locator(checkout_page.SHIPPING_INFO).inner_text()


@pytest.mark.checkout
@pytest.mark.pass_case
def test_checkout_step2_calculates_8_percent_tax(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    std_inventory.add_to_cart("tta-practice-backpack")  # $29.99
    std_inventory.add_to_cart("tta-bike-light")         # $9.99
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "560001")
    checkout_page.page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
    sub, tax, total = checkout_page.get_totals()
    assert sub == pytest.approx(39.98, abs=0.01)
    assert tax == pytest.approx(round(39.98 * 0.08, 2), abs=0.01)
    assert total == pytest.approx(round(sub + tax, 2), abs=0.01)


@pytest.mark.checkout
@pytest.mark.pass_case
def test_checkout_complete_clears_cart(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    std_inventory.add_to_cart("tta-junior-tester-onesie")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "560001")
    checkout_page.page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
    checkout_page.finish_order()
    assert "checkout-complete" in checkout_page.page.url
    cart_page.open()
    assert cart_page.is_empty()


@pytest.mark.checkout
@pytest.mark.pass_case
def test_checkout_cancel_returns_to_cart(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    std_inventory.add_to_cart("tta-bolt-tshirt")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "560001")
    checkout_page.page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
    checkout_page.page.click(checkout_page.CANCEL_BTN)
    checkout_page.page.wait_for_url(re.compile(r".*/cart(\.html)?$"))
    assert "cart" in checkout_page.page.url


@pytest.mark.cart
@pytest.mark.pass_case
def test_side_menu_reset_app_state_clears_cart(std_inventory: InventoryPage):
    std_inventory.add_to_cart("tta-practice-backpack")
    assert std_inventory.get_cart_count() == 1
    std_inventory.reset_app_state()
    assert std_inventory.get_cart_count() == 0


@pytest.mark.checkout
@pytest.mark.fail_case
def test_checkout_problem_user_first_submit_clears_firstname_fail(
    login_page: LoginPage,
    inventory_page: InventoryPage,
    cart_page: CartPage,
    checkout_page: CheckoutPage,
):
    """Catches problem_user bug: first valid submit clears First Name and errors instead of advancing."""
    login_page.open()
    login_page.login("problem_user")
    inventory_page.add_to_cart("tta-practice-backpack")
    inventory_page.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "560001")
    assert "checkout-step-two" in checkout_page.page.url


@pytest.mark.cart
@pytest.mark.fail_case
def test_cart_empty_cart_blocks_checkout_fail(std_inventory: InventoryPage, cart_page: CartPage):
    """Catches missing validation: TTACart allows navigating to checkout even when cart is empty."""
    std_inventory.open_cart()
    assert cart_page.is_empty()
    cart_page.proceed_to_checkout()
    assert "cart" in cart_page.page.url and "checkout" not in cart_page.page.url


@pytest.mark.checkout
@pytest.mark.fail_case
def test_checkout_step2_tax_exempt_assertion_fail(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    """Intentional fail case: asserts 0% tax on a taxable order to showcase numeric diff failure."""
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "560001")
    checkout_page.page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
    _, tax, _ = checkout_page.get_totals()
    assert tax == 0.0
