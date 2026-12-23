"""Authentication & session guard tests for TTACart (12 tests: 10 pass, 2 fail)."""
from __future__ import annotations

import re

import pytest

from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_standard_user_login_success(login_page: LoginPage):
    login_page.open()
    elapsed = login_page.login("standard_user")
    assert "inventory" in login_page.page.url
    assert elapsed < 3000


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_login_page_displays_demo_credentials(login_page: LoginPage):
    login_page.open()
    hint = login_page.page.locator(login_page.CREDENTIALS_HINT).inner_text()
    assert "standard_user" in hint
    assert "locked_out_user" in hint
    assert "error_user" in hint


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_empty_username_shows_error(login_page: LoginPage):
    login_page.open()
    login_page.submit_raw("", "tta_secret")
    assert login_page.is_error_visible()
    assert "Username is required" in login_page.get_error_text()


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_empty_password_shows_error(login_page: LoginPage):
    login_page.open()
    login_page.submit_raw("standard_user", "")
    assert login_page.is_error_visible()
    assert "Password is required" in login_page.get_error_text()


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_invalid_password_shows_error(login_page: LoginPage):
    login_page.open()
    login_page.submit_raw("standard_user", "wrong_pass")
    assert "do not match any user" in login_page.get_error_text()


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_unknown_username_shows_error(login_page: LoginPage):
    login_page.open()
    login_page.submit_raw("ghost_user", "tta_secret")
    assert "do not match any user" in login_page.get_error_text()


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_locked_out_user_error(login_page: LoginPage):
    login_page.open()
    login_page.submit_raw("locked_out_user", "tta_secret")
    assert "locked out" in login_page.get_error_text().lower()


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_unauthenticated_inventory_redirects(inventory_page: InventoryPage):
    inventory_page.open()
    inventory_page.page.wait_for_url(re.compile(r".*/ttacart/?(index\.html)?$"))
    assert "inventory" not in inventory_page.page.url


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_unauthenticated_cart_redirects(login_page: LoginPage):
    login_page.goto("cart.html")
    login_page.page.wait_for_url(re.compile(r".*/ttacart/?(index\.html)?$"))
    assert "cart" not in login_page.page.url


@pytest.mark.auth
@pytest.mark.pass_case
def test_auth_logout_clears_session(std_inventory: InventoryPage):
    std_inventory.logout()
    assert "inventory" not in std_inventory.page.url
    std_inventory.open()
    std_inventory.page.wait_for_url(re.compile(r".*/ttacart/?(index\.html)?$"))


@pytest.mark.auth
@pytest.mark.fail_case
def test_auth_locked_out_user_cannot_reach_inventory_strict_fail(login_page: LoginPage):
    """Intentional fail case: asserts locked_out_user can log in to demonstrate failure reporting."""
    login_page.open()
    login_page.submit_raw("locked_out_user", "tta_secret")
    assert "inventory" in login_page.page.url


@pytest.mark.auth
@pytest.mark.fail_case
def test_auth_demo_password_not_exposed_in_dom_fail(login_page: LoginPage):
    """Intentional fail case: flags that demo password text is visible in the login hint DOM."""
    login_page.open()
    body_text = login_page.page.locator("body").inner_text()
    assert "tta_secret" not in body_text
