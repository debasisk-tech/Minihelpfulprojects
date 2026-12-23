"""Performance SLA tests for TTACart (6 tests)."""
from __future__ import annotations

import re
import time

import pytest

from pages.cart_page import CartPage
from pages.checkout_page import CheckoutPage
from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage


@pytest.mark.performance
def test_perf_login_page_load_under_2s(login_page: LoginPage):
    elapsed_ms = login_page.open()
    assert elapsed_ms < 2000, f"Login page load took {elapsed_ms} ms"


@pytest.mark.performance
def test_perf_standard_user_login_under_1500ms(login_page: LoginPage):
    login_page.open()
    elapsed_ms = login_page.login("standard_user")
    assert elapsed_ms < 1500, f"standard_user login took {elapsed_ms} ms"


@pytest.mark.performance
def test_perf_glitch_user_login_sla_breach(login_page: LoginPage):
    """Verifies SLA enforcement: performance_glitch_user's 4000ms delay breaches the 2000ms budget."""
    login_page.open()
    elapsed_ms = login_page.login("performance_glitch_user")
    assert elapsed_ms < 2000, f"SLA BREACH: performance_glitch_user login took {elapsed_ms} ms (>2000 ms)"


@pytest.mark.performance
def test_perf_inventory_dom_interactive_under_2s(std_inventory: InventoryPage):
    nav_ms = std_inventory.page.evaluate(
        "() => { const n = performance.getEntriesByType('navigation')[0]; "
        "return n ? Math.round(n.domInteractive) : 0; }"
    )
    assert nav_ms < 2000, f"domInteractive took {nav_ms} ms"


@pytest.mark.performance
def test_perf_sort_interaction_under_500ms(std_inventory: InventoryPage):
    t0 = time.perf_counter()
    std_inventory.sort_by("hilo")
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    assert elapsed_ms < 500, f"Sort took {elapsed_ms} ms"


@pytest.mark.performance
def test_perf_checkout_e2e_under_5s(
    std_inventory: InventoryPage, cart_page: CartPage, checkout_page: CheckoutPage
):
    t0 = time.perf_counter()
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.open_cart()
    cart_page.proceed_to_checkout()
    checkout_page.fill_step_one("Debasis", "Tester", "560001")
    checkout_page.page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
    checkout_page.finish_order()
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    assert elapsed_ms < 5000, f"Checkout E2E took {elapsed_ms} ms"
