"""Inventory catalog, sorting, product detail, and user-trait tests (18 tests: 13 pass, 5 fail)."""
from __future__ import annotations

import pytest

from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_displays_all_six_products(std_inventory: InventoryPage):
    names = std_inventory.get_item_names()
    assert len(names) == 6
    assert "TTA Practice Backpack" in names


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_product_prices_are_positive(std_inventory: InventoryPage):
    prices = std_inventory.get_item_prices()
    assert len(prices) == 6
    assert all(p > 0 for p in prices)


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_sort_az_alphabetical(std_inventory: InventoryPage):
    std_inventory.sort_by("az")
    names = std_inventory.get_item_names()
    assert names == sorted(names)


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_sort_za_reverse_alphabetical(std_inventory: InventoryPage):
    std_inventory.sort_by("za")
    names = std_inventory.get_item_names()
    assert names == sorted(names, reverse=True)


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_sort_price_low_to_high(std_inventory: InventoryPage):
    std_inventory.sort_by("lohi")
    prices = std_inventory.get_item_prices()
    assert prices == sorted(prices)


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_sort_price_high_to_low(std_inventory: InventoryPage):
    std_inventory.sort_by("hilo")
    prices = std_inventory.get_item_prices()
    assert prices == sorted(prices, reverse=True)


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_sort_persists_across_reload(std_inventory: InventoryPage):
    std_inventory.sort_by("hilo")
    std_inventory.page.reload(wait_until="domcontentloaded")
    prices = std_inventory.get_item_prices()
    assert prices == sorted(prices, reverse=True)


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_add_single_item_updates_badge(std_inventory: InventoryPage):
    std_inventory.add_to_cart("tta-practice-backpack")
    assert std_inventory.get_cart_count() == 1


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_add_multiple_items_updates_badge(std_inventory: InventoryPage):
    std_inventory.add_to_cart("tta-practice-backpack")
    std_inventory.add_to_cart("tta-bike-light")
    assert std_inventory.get_cart_count() == 2


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_remove_item_toggles_button_and_badge(std_inventory: InventoryPage):
    std_inventory.add_to_cart("tta-bolt-tshirt")
    assert std_inventory.get_cart_count() == 1
    std_inventory.remove_from_cart("tta-bolt-tshirt")
    assert std_inventory.get_cart_count() == 0


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_open_product_detail_page(std_inventory: InventoryPage):
    std_inventory.open_item_detail("tta-fleece-jacket")
    title = std_inventory.page.locator('[data-test="inventory-item-name"]').inner_text()
    assert "TTA Fleece Jacket" in title


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_invalid_product_id_shows_not_found(std_inventory: InventoryPage):
    std_inventory.open_item_detail("non-existent-sku")
    assert "Product not found" in std_inventory.page.locator('[data-test="not-found"]').inner_text()


@pytest.mark.inventory
@pytest.mark.pass_case
def test_inv_side_menu_open_and_close(std_inventory: InventoryPage):
    std_inventory.open_menu()
    assert std_inventory.page.locator(f"{std_inventory.SIDE_MENU}.is-open").is_visible()
    std_inventory.close_menu()
    assert not std_inventory.page.locator(f"{std_inventory.SIDE_MENU}.is-open").is_visible()


@pytest.mark.inventory
@pytest.mark.fail_case
def test_inv_problem_user_image_mismatch_fail(login_page: LoginPage, inventory_page: InventoryPage):
    """Catches problem_user bug: backpack card renders bike-light SVG instead of backpack SVG."""
    login_page.open()
    login_page.login("standard_user")
    std_svg = inventory_page.get_card_svg_markup(0)
    inventory_page.logout()

    login_page.login("problem_user")
    prob_svg = inventory_page.get_card_svg_markup(0)
    assert prob_svg == std_svg


@pytest.mark.inventory
@pytest.mark.fail_case
def test_inv_problem_user_sort_za_broken_fail(login_page: LoginPage, inventory_page: InventoryPage):
    """Catches problem_user bug: Z-A sort dropdown selection is ignored."""
    login_page.open()
    login_page.login("problem_user")
    inventory_page.sort_by("za")
    names = inventory_page.get_item_names()
    assert names == sorted(names, reverse=True)


@pytest.mark.inventory
@pytest.mark.fail_case
def test_inv_problem_user_sort_lohi_broken_fail(login_page: LoginPage, inventory_page: InventoryPage):
    """Catches problem_user bug: low-to-high price sort is ignored."""
    login_page.open()
    login_page.login("problem_user")
    inventory_page.sort_by("lohi")
    prices = inventory_page.get_item_prices()
    assert prices == sorted(prices)


@pytest.mark.inventory
@pytest.mark.fail_case
def test_inv_visual_user_no_visual_regression_class_fail(login_page: LoginPage, inventory_page: InventoryPage):
    """Catches visual_user layout regression marker on body."""
    login_page.open()
    login_page.login("visual_user")
    classes = inventory_page.page.locator("body").get_attribute("class") or ""
    assert "visual-user" not in classes


@pytest.mark.inventory
@pytest.mark.fail_case
def test_inv_problem_user_detail_image_mismatch_fail(login_page: LoginPage, inventory_page: InventoryPage):
    """Catches problem_user wrong SVG on product detail view."""
    login_page.open()
    login_page.login("standard_user")
    inventory_page.open_item_detail("tta-bike-light")
    std_svg = inventory_page.page.locator("#inventory-detail .item-img").inner_html()
    inventory_page.logout()

    login_page.login("problem_user")
    inventory_page.open_item_detail("tta-bike-light")
    prob_svg = inventory_page.page.locator("#inventory-detail .item-img").inner_html()
    assert prob_svg == std_svg
