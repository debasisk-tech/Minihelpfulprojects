# Sample Test Questions & Expected Results

Use these sample problem descriptions in the Streamlit UI (`http://localhost:8501`) to test all triaging and Jira ticket creation paths against `MYNTRASYN`.

> **Disclaimer:** All test queries and `MYNTRASYN` bug records are **100% synthetic** for educational/portfolio use. Myntra is used solely as a hypothetical case study and this project is not affiliated with Myntra.com.

---

## 1–3: Previously Resolved Bugs (`Search Scope: All Bugs` or `Resolved Bugs Only`)

1. **Login & Authentication (`Done` — e.g. `MYNTRASYN-85`):**
   - **Input:** `Users are intermittently redirected back to the login page after entering valid credentials.`
   - **Expected:** `Category A: Existing Resolved Bug` with confirmed RCA, resolution, and workaround.

2. **Payments (`Done` — e.g. `MYNTRASYN-198` / `MYNTRASYN-150`):**
   - **Input:** `My UPI payment succeeded at the bank but the order stays in payment pending.`
   - **Expected:** `Category A: Existing Resolved Bug` with confirmed callback-timeout RCA and reconciliation fix.

3. **Wishlist (`Done` — e.g. `MYNTRASYN-56`):**
   - **Input:** `Items removed from my wishlist keep reappearing after refreshing the page.`
   - **Expected:** `Category A: Existing Resolved Bug` with server-confirmed removal fix.

---

## 4–5: Unresolved Bugs (`Search Scope: Unresolved Bugs Only` or `All Bugs` for newly created tickets)

*(For seeded issues that have resolved siblings, switch sidebar **Search Scope** to **Unresolved Bugs Only**.)*

4. **Open / `To Do` Bug (`MYNTRASYN-236`):**
   - **Input:** `Items removed from wishlist reappear after page refresh when the session has been active for a while.`
   - **Expected:** Shows `To Do` status and **"Still Under Investigation"** warning (no confirmed RCA or resolution).

5. **`In Progress` Bug (`MYNTRASYN-234`):**
   - **Input:** `Payment succeeds at the bank but order remains stuck in payment pending.`
   - **Expected:** Shows `In Progress` / `To Do` tickets under investigation with no unconfirmed RCA.

*(Note: `Apple Vision Pro spatial 3D try-on shader crashes with Metal error 4096.` and `Voice search in Tamil on Android Auto shopping widget returns HTTP 500.` were created in `MYNTRASYN` during testing and now match as **Category B: Existing Unresolved Bug**.)*

---

## 6–7: Fresh New Bugs Not in Jira (`Search Scope: All Bugs`)

6. **Smartwatch / WearOS Checkout:**
   - **Input:** `One-tap reorder on WearOS smartwatch app fails with Bluetooth GATT timeout 133.`
   - **Expected:** `Category C: New or Unmatched Bug` → opens the 12-field **Report a New Bug** form, structured preview, and confirmation checkbox.

7. **Foldable Device / Multi-Window Cart:**
   - **Input:** `Dragging a product image from split-screen gallery into Samsung Galaxy Z Fold cart freezes the price badge.`
   - **Expected:** `Category C: New or Unmatched Bug` → offers the new bug reporting workflow.

---

## Sample Copy-Paste Data for the 12-Field New Bug Form

- **Bug Summary \*:** `One-tap reorder on WearOS smartwatch app fails with Bluetooth GATT timeout 133`
- **Detailed Description \*:** `Tapping one-tap reorder from the recent orders tile on a WearOS smartwatch fails with Bluetooth GATT timeout 133 instead of handing off checkout to the paired phone.`
- **Affected Area \*:** `Wearables / Checkout`
- **Environment:** `Production`
- **Browser and Operating System:** `WearOS 5 / Android 15`
- **Steps to Reproduce \*:**
  ```text
  1. Open Myntra companion tile on WearOS smartwatch.
  2. Tap "One-Tap Reorder" on a previous order.
  3. Observe Bluetooth GATT timeout 133 error.
  ```
- **Expected Result \*:** `Checkout handoff opens on the paired phone.`
- **Actual Result \*:** `Watch displays Bluetooth GATT timeout 133 and aborts.`
- **Frequency:** `Always`
- **Reproducibility:** `Always`
- **Customer Impact:** `Medium`
- **Priority \*:** `High`
