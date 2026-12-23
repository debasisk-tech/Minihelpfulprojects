"""Page Objects for TTACart Checkout Step 1, Step 2, and Complete pages."""
from __future__ import annotations

import re

from pages.base_page import BasePage


class CheckoutPage(BasePage):
    """Encapsulates Checkout Step 1 form, Step 2 overview/totals, and order completion."""

    FIRST_NAME = "#first-name"
    LAST_NAME = "#last-name"
    POSTAL_CODE = "#postal-code"
    SUBMIT_BTN = '[data-test="continue"]'
    ERROR_BOX = "#checkout-error"

    PAYMENT_INFO = '[data-test="payment-info-value"]'
    SHIPPING_INFO = '[data-test="shipping-info-value"]'
    SUBTOTAL_LABEL = '[data-test="subtotal-label"]'
    TAX_LABEL = '[data-test="tax-label"]'
    TOTAL_LABEL = '[data-test="total-label"]'
    CANCEL_BTN = '[data-test="cancel"]'
    FINISH_BTN = '[data-test="finish"]'

    def fill_step_one(self, first_name: str, last_name: str, postal_code: str, bypass_required: bool = False) -> None:
        if bypass_required:
            self.page.evaluate(
                "() => { document.querySelectorAll('#checkout-form input').forEach(el => el.removeAttribute('required')); }"
            )
        self.page.fill(self.FIRST_NAME, first_name)
        self.page.fill(self.LAST_NAME, last_name)
        self.page.fill(self.POSTAL_CODE, postal_code)
        self.step_screenshot("checkout_step_one_filled")
        self.page.click(self.SUBMIT_BTN)

    def get_error_text(self) -> str:
        return self.page.locator(self.ERROR_BOX).inner_text().strip()

    def get_totals(self) -> tuple[float, float, float]:
        """Return (subtotal, tax, total) parsed from Checkout Step 2."""
        sub = float(self.page.locator(self.SUBTOTAL_LABEL).inner_text().split("$")[-1])
        tax = float(self.page.locator(self.TAX_LABEL).inner_text().split("$")[-1])
        tot = float(self.page.locator(self.TOTAL_LABEL).inner_text().split("$")[-1])
        self.step_screenshot("checkout_step_two_summary")
        return sub, tax, tot

    def finish_order(self) -> None:
        self.page.click(self.FINISH_BTN)
        self.page.wait_for_url(re.compile(r".*/checkout-complete(\.html)?$"))
        self.step_screenshot("checkout_complete")
