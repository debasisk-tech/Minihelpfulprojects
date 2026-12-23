"""Catalog of all 60 TTACart Playwright test cases with JQL-queryable metadata."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TestCaseMeta:
    id: str
    nodeid: str
    title: str
    suite: str       # auth | inventory | cart | checkout | performance | flaky
    outcome: str     # pass | fail | performance | flaky
    user: str        # standard_user | locked_out_user | problem_user | performance_glitch_user | error_user | visual_user
    priority: str    # P0 | P1 | P2
    tags: tuple[str, ...]


def _tc(
    idx: int,
    file_name: str,
    func_name: str,
    title: str,
    suite: str,
    outcome: str,
    user: str = "standard_user",
    priority: str = "P1",
    tags: tuple[str, ...] = (),
) -> TestCaseMeta:
    return TestCaseMeta(
        id=f"TTA-{idx:03d}",
        nodeid=f"tests/{file_name}::{func_name}",
        title=title,
        suite=suite,
        outcome=outcome,
        user=user,
        priority=priority,
        tags=tags,
    )


TEST_CATALOG: tuple[TestCaseMeta, ...] = (
    # --- AUTH (12: 10 pass, 2 fail) ---
    _tc(1, "test_auth.py", "test_auth_standard_user_login_success", "Standard user logs in successfully", "auth", "pass", "standard_user", "P0", ("smoke", "login")),
    _tc(2, "test_auth.py", "test_auth_login_page_displays_demo_credentials", "Login page displays accepted usernames hint", "auth", "pass", "standard_user", "P2", ("ui", "login")),
    _tc(3, "test_auth.py", "test_auth_empty_username_shows_error", "Empty username triggers required error", "auth", "pass", "standard_user", "P1", ("validation", "negative")),
    _tc(4, "test_auth.py", "test_auth_empty_password_shows_error", "Empty password triggers required error", "auth", "pass", "standard_user", "P1", ("validation", "negative")),
    _tc(5, "test_auth.py", "test_auth_invalid_password_shows_error", "Invalid password shows mismatch error", "auth", "pass", "standard_user", "P0", ("security", "negative")),
    _tc(6, "test_auth.py", "test_auth_unknown_username_shows_error", "Unknown username shows mismatch error", "auth", "pass", "standard_user", "P1", ("negative", "login")),
    _tc(7, "test_auth.py", "test_auth_locked_out_user_error", "Locked out user sees locked-out message", "auth", "pass", "locked_out_user", "P0", ("security", "locked")),
    _tc(8, "test_auth.py", "test_auth_unauthenticated_inventory_redirects", "Unauthenticated /inventory.html redirects to login", "auth", "pass", "standard_user", "P0", ("security", "guard")),
    _tc(9, "test_auth.py", "test_auth_unauthenticated_cart_redirects", "Unauthenticated /cart.html redirects to login", "auth", "pass", "standard_user", "P0", ("security", "guard")),
    _tc(10, "test_auth.py", "test_auth_logout_clears_session", "Logout clears session and blocks back navigation", "auth", "pass", "standard_user", "P0", ("smoke", "session")),
    _tc(11, "test_auth.py", "test_auth_locked_out_user_cannot_reach_inventory_strict_fail", "Intentional Fail: assert locked_out_user enters inventory", "auth", "fail", "locked_out_user", "P1", ("bug-demo", "locked")),
    _tc(12, "test_auth.py", "test_auth_demo_password_not_exposed_in_dom_fail", "Intentional Fail: demo password exposed in DOM hint", "auth", "fail", "standard_user", "P2", ("security", "bug-demo")),

    # --- INVENTORY (18: 13 pass, 5 fail) ---
    _tc(13, "test_inventory.py", "test_inv_displays_all_six_products", "Inventory displays all 6 TTACart products", "inventory", "pass", "standard_user", "P0", ("smoke", "catalog")),
    _tc(14, "test_inventory.py", "test_inv_product_prices_are_positive", "All product prices are positive numbers", "inventory", "pass", "standard_user", "P1", ("catalog", "pricing")),
    _tc(15, "test_inventory.py", "test_inv_sort_az_alphabetical", "Sort products Name (A to Z)", "inventory", "pass", "standard_user", "P1", ("sort", "catalog")),
    _tc(16, "test_inventory.py", "test_inv_sort_za_reverse_alphabetical", "Sort products Name (Z to A)", "inventory", "pass", "standard_user", "P1", ("sort", "catalog")),
    _tc(17, "test_inventory.py", "test_inv_sort_price_low_to_high", "Sort products Price (low to high)", "inventory", "pass", "standard_user", "P1", ("sort", "pricing")),
    _tc(18, "test_inventory.py", "test_inv_sort_price_high_to_low", "Sort products Price (high to low)", "inventory", "pass", "standard_user", "P1", ("sort", "pricing")),
    _tc(19, "test_inventory.py", "test_inv_sort_persists_across_reload", "Selected sort order persists across reload", "inventory", "pass", "standard_user", "P2", ("sort", "persistence")),
    _tc(20, "test_inventory.py", "test_inv_add_single_item_updates_badge", "Adding 1 item updates cart badge to 1", "inventory", "pass", "standard_user", "P0", ("smoke", "cart")),
    _tc(21, "test_inventory.py", "test_inv_add_multiple_items_updates_badge", "Adding 2 items updates cart badge to 2", "inventory", "pass", "standard_user", "P1", ("cart", "catalog")),
    _tc(22, "test_inventory.py", "test_inv_remove_item_toggles_button_and_badge", "Removing item resets button and cart badge", "inventory", "pass", "standard_user", "P1", ("cart", "toggle")),
    _tc(23, "test_inventory.py", "test_inv_open_product_detail_page", "Clicking product opens detail page", "inventory", "pass", "standard_user", "P1", ("detail", "navigation")),
    _tc(24, "test_inventory.py", "test_inv_invalid_product_id_shows_not_found", "Invalid product ID displays Product not found", "inventory", "pass", "standard_user", "P2", ("detail", "negative")),
    _tc(25, "test_inventory.py", "test_inv_side_menu_open_and_close", "Hamburger side menu opens and closes cleanly", "inventory", "pass", "standard_user", "P2", ("ui", "menu")),
    _tc(26, "test_inventory.py", "test_inv_problem_user_image_mismatch_fail", "Bug Catch: problem_user renders swapped product SVG", "inventory", "fail", "problem_user", "P0", ("bug", "image")),
    _tc(27, "test_inventory.py", "test_inv_problem_user_sort_za_broken_fail", "Bug Catch: problem_user ignores Z-A sort", "inventory", "fail", "problem_user", "P1", ("bug", "sort")),
    _tc(28, "test_inventory.py", "test_inv_problem_user_sort_lohi_broken_fail", "Bug Catch: problem_user ignores low-to-high sort", "inventory", "fail", "problem_user", "P1", ("bug", "sort")),
    _tc(29, "test_inventory.py", "test_inv_visual_user_no_visual_regression_class_fail", "Bug Catch: visual_user applies visual-user CSS class", "inventory", "fail", "visual_user", "P1", ("bug", "visual")),
    _tc(30, "test_inventory.py", "test_inv_problem_user_detail_image_mismatch_fail", "Bug Catch: problem_user detail page shows wrong SVG", "inventory", "fail", "problem_user", "P2", ("bug", "detail")),

    # --- CART & CHECKOUT (16: 13 pass, 3 fail) ---
    _tc(31, "test_cart_checkout.py", "test_cart_empty_state_message", "Empty cart shows 'Your cart is empty.'", "cart", "pass", "standard_user", "P1", ("cart", "empty")),
    _tc(32, "test_cart_checkout.py", "test_cart_displays_added_item_and_qty", "Cart displays added item and QTY 1", "cart", "pass", "standard_user", "P0", ("smoke", "cart")),
    _tc(33, "test_cart_checkout.py", "test_cart_remove_item_empties_cart", "Removing last cart item restores empty message", "cart", "pass", "standard_user", "P1", ("cart", "remove")),
    _tc(34, "test_cart_checkout.py", "test_cart_continue_shopping_returns_to_inventory", "Continue Shopping navigates back to inventory", "cart", "pass", "standard_user", "P2", ("cart", "navigation")),
    _tc(35, "test_cart_checkout.py", "test_cart_persists_across_page_reload", "Cart items persist across browser reload", "cart", "pass", "standard_user", "P1", ("cart", "persistence")),
    _tc(36, "test_cart_checkout.py", "test_checkout_step1_empty_first_name_error", "Checkout Step 1 requires First Name", "checkout", "pass", "standard_user", "P1", ("validation", "negative")),
    _tc(37, "test_cart_checkout.py", "test_checkout_step1_empty_last_name_error", "Checkout Step 1 requires Last Name", "checkout", "pass", "standard_user", "P1", ("validation", "negative")),
    _tc(38, "test_cart_checkout.py", "test_checkout_step1_empty_postal_code_error", "Checkout Step 1 requires Postal Code", "checkout", "pass", "standard_user", "P1", ("validation", "negative")),
    _tc(39, "test_cart_checkout.py", "test_checkout_step2_displays_payment_and_shipping", "Checkout Step 2 shows payment & shipping info", "checkout", "pass", "standard_user", "P1", ("checkout", "summary")),
    _tc(40, "test_cart_checkout.py", "test_checkout_step2_calculates_8_percent_tax", "Checkout Step 2 calculates 8% tax and total accurately", "checkout", "pass", "standard_user", "P0", ("smoke", "pricing")),
    _tc(41, "test_cart_checkout.py", "test_checkout_complete_clears_cart", "Completing checkout clears shopping cart", "checkout", "pass", "standard_user", "P0", ("smoke", "e2e")),
    _tc(42, "test_cart_checkout.py", "test_checkout_cancel_returns_to_cart", "Canceling Checkout Step 2 returns to cart", "checkout", "pass", "standard_user", "P2", ("checkout", "navigation")),
    _tc(43, "test_cart_checkout.py", "test_side_menu_reset_app_state_clears_cart", "Reset App State clears cart badge immediately", "cart", "pass", "standard_user", "P1", ("menu", "reset")),
    _tc(44, "test_cart_checkout.py", "test_checkout_problem_user_first_submit_clears_firstname_fail", "Bug Catch: problem_user clears First Name on 1st submit", "checkout", "fail", "problem_user", "P0", ("bug", "checkout")),
    _tc(45, "test_cart_checkout.py", "test_cart_empty_cart_blocks_checkout_fail", "Bug Catch: empty cart allows clicking Checkout", "cart", "fail", "standard_user", "P1", ("bug", "validation")),
    _tc(46, "test_cart_checkout.py", "test_checkout_step2_tax_exempt_assertion_fail", "Intentional Fail: asserts 0% tax on taxable order", "checkout", "fail", "standard_user", "P2", ("bug-demo", "pricing")),

    # --- PERFORMANCE (6) ---
    _tc(47, "test_performance.py", "test_perf_login_page_load_under_2s", "Login page DOMContentLoaded under 2000 ms", "performance", "performance", "standard_user", "P1", ("perf", "sla")),
    _tc(48, "test_performance.py", "test_perf_standard_user_login_under_1500ms", "standard_user login completes under 1500 ms", "performance", "performance", "standard_user", "P0", ("perf", "sla")),
    _tc(49, "test_performance.py", "test_perf_glitch_user_login_sla_breach", "SLA Breach Catch: performance_glitch_user 4s login delay", "performance", "performance", "performance_glitch_user", "P0", ("perf", "bug")),
    _tc(50, "test_performance.py", "test_perf_inventory_dom_interactive_under_2s", "Inventory domInteractive under 2000 ms", "performance", "performance", "standard_user", "P1", ("perf", "sla")),
    _tc(51, "test_performance.py", "test_perf_sort_interaction_under_500ms", "Client-side product sort completes under 500 ms", "performance", "performance", "standard_user", "P2", ("perf", "sort")),
    _tc(52, "test_performance.py", "test_perf_checkout_e2e_under_5s", "End-to-end checkout completes under 5000 ms", "performance", "performance", "standard_user", "P1", ("perf", "e2e")),

    # --- FLAKY (8: error_user 30% dropped cart clicks) ---
    _tc(53, "test_flaky.py", "test_flaky_error_user_add_backpack", "Flaky: error_user add Backpack (30% click drop)", "flaky", "flaky", "error_user", "P1", ("flaky", "cart")),
    _tc(54, "test_flaky.py", "test_flaky_error_user_add_bike_light", "Flaky: error_user add Bike Light (30% click drop)", "flaky", "flaky", "error_user", "P1", ("flaky", "cart")),
    _tc(55, "test_flaky.py", "test_flaky_error_user_add_bolt_tshirt", "Flaky: error_user add Bolt T-Shirt (30% click drop)", "flaky", "flaky", "error_user", "P2", ("flaky", "cart")),
    _tc(56, "test_flaky.py", "test_flaky_error_user_add_fleece_jacket", "Flaky: error_user add Fleece Jacket (30% click drop)", "flaky", "flaky", "error_user", "P2", ("flaky", "cart")),
    _tc(57, "test_flaky.py", "test_flaky_error_user_add_onesie", "Flaky: error_user add Onesie (30% click drop)", "flaky", "flaky", "error_user", "P2", ("flaky", "cart")),
    _tc(58, "test_flaky.py", "test_flaky_error_user_add_red_tshirt", "Flaky: error_user add Red T-Shirt (30% click drop)", "flaky", "flaky", "error_user", "P2", ("flaky", "cart")),
    _tc(59, "test_flaky.py", "test_flaky_error_user_add_two_items", "Flaky: error_user add 2 items consecutively", "flaky", "flaky", "error_user", "P0", ("flaky", "cart")),
    _tc(60, "test_flaky.py", "test_flaky_error_user_toggle_add_and_remove", "Flaky: error_user add then remove toggle", "flaky", "flaky", "error_user", "P1", ("flaky", "toggle")),
)
