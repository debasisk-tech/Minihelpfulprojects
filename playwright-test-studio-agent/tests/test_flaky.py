"""Intentionally flaky tests using error_user (30% dropped cart clicks in TTACart) (8 tests)."""
from __future__ import annotations

import pytest

from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage


def _login_error_user(login_page: LoginPage, inventory_page: InventoryPage) -> InventoryPage:
    login_page.open()
    login_page.login("error_user")
    return inventory_page


@pytest.mark.flaky
def test_flaky_error_user_add_backpack(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("tta-practice-backpack")
    assert inv.get_cart_count() == 1


@pytest.mark.flaky
def test_flaky_error_user_add_bike_light(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("tta-bike-light")
    assert inv.get_cart_count() == 1


@pytest.mark.flaky
def test_flaky_error_user_add_bolt_tshirt(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("tta-bolt-tshirt")
    assert inv.get_cart_count() == 1


@pytest.mark.flaky
def test_flaky_error_user_add_fleece_jacket(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("tta-fleece-jacket")
    assert inv.get_cart_count() == 1


@pytest.mark.flaky
def test_flaky_error_user_add_onesie(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("tta-junior-tester-onesie")
    assert inv.get_cart_count() == 1


@pytest.mark.flaky
def test_flaky_error_user_add_red_tshirt(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("test-allthethings-tshirt-red")
    assert inv.get_cart_count() == 1


@pytest.mark.flaky
def test_flaky_error_user_add_two_items(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("tta-practice-backpack")
    inv.add_to_cart("tta-bike-light")
    assert inv.get_cart_count() == 2


@pytest.mark.flaky
def test_flaky_error_user_toggle_add_and_remove(login_page: LoginPage, inventory_page: InventoryPage):
    inv = _login_error_user(login_page, inventory_page)
    inv.add_to_cart("tta-practice-backpack")
    assert inv.get_cart_count() == 1
    inv.remove_from_cart("tta-practice-backpack")
    assert inv.get_cart_count() == 0
