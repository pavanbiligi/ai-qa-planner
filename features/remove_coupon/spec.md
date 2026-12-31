Feature: Remove Applied Coupon at Checkout
As a user who has already applied a coupon code on the checkout page,
I want to click Remove next to the applied coupon so that my order total returns to the original price.

## Clarified Rules (Gate 1 - 2026-12-31)
- **Q1 (UI/State):** Previously confirmed: user can remove or replace an already applied coupon before finalizing the order. Does this still apply here, or did it change?
  - **Confirmed:** Remains Same
- **Q2 (Business Rule):** Previously confirmed: coupon discount applies to item subtotal only. Does this still apply here, or did it change?
  - **Confirmed:** yes it applies to Subtotal
- **Q3 (Business Rule):** Previously confirmed: one coupon per order. Does this still apply here, or did it change?
  - **Confirmed:** remains Same
- **Q4 (UI/State):** Previously confirmed: coupon code must remove if they add on applied product. Does this still apply here, or did it change?
  - **Confirmed:** yes remaisn same
- **Q5 (UI/State):** Is there a confirmation prompt (modal/dialog) upon clicking 'Remove', or is the coupon removed immediately?
  - **Confirmed:** no not requried
- **Q6 (UI/State):** After removal, does the checkout UI display a notification/toast confirming removal, and does the coupon input box reappear as empty and editable?
  - **Confirmed:** it can state no coupon applied
- **Q7 (Negative/Error):** What is the expected behavior and error message if the remove coupon API call fails (e.g., network error or server 500)?
  - **Confirmed:** server 500
- **Q8 (Business Rule):** If a single-use or limited-use coupon is removed before order placement, is the coupon reservation immediately released so the user can re-apply it?
  - **Confirmed:** No not requried to apply
- **Q9 (Security):** Can the 'Remove' action be triggered concurrently with 'Place Order' or repeatedly in rapid succession (double-click)?
  - **Confirmed:** No should not happend


## Clarified Rules (Gate 1 - 2026-12-31)
- **Q1 (UI/State):** Previously confirmed: user can remove or replace an already applied coupon before finalizing the order. Does this still apply here, or did it change?
  - **Confirmed:** Remains Same
- **Q2 (Business Rule):** Previously confirmed: coupon discount applies to item subtotal only. Does this still apply here, or did it change?
  - **Confirmed:** yes it applies to Subtotal
- **Q3 (Business Rule):** Previously confirmed: one coupon per order. Does this still apply here, or did it change?
  - **Confirmed:** remains Same
- **Q4 (UI/State):** Previously confirmed: coupon code must remove if they add on applied product. Does this still apply here, or did it change?
  - **Confirmed:** yes remaisn same
- **Q5 (UI/State):** Is there a confirmation prompt (modal/dialog) upon clicking 'Remove', or is the coupon removed immediately?
  - **Confirmed:** no not requried
- **Q6 (UI/State):** After removal, does the checkout UI display a notification/toast confirming removal, and does the coupon input box reappear as empty and editable?
  - **Confirmed:** it can state no coupon applied
- **Q7 (Negative/Error):** What is the expected behavior and error message if the remove coupon API call fails (e.g., network error or server 500)?
  - **Confirmed:** server 500
- **Q8 (Business Rule):** If a single-use or limited-use coupon is removed before order placement, is the coupon reservation immediately released so the user can re-apply it?
  - **Confirmed:** No not requried to apply
- **Q9 (Security):** Can the 'Remove' action be triggered concurrently with 'Place Order' or repeatedly in rapid succession (double-click)?
  - **Confirmed:** No should not happend


## Clarified Rules (Gate 1 - 2026-12-31)
- **Q1 (UI/State):** Previously confirmed: user can remove or replace an already applied coupon before finalizing the order. Does this still apply here, or did it change?
  - **Confirmed:** Remains Same
- **Q2 (Business Rule):** Previously confirmed: coupon discount applies to item subtotal only. Does this still apply here, or did it change?
  - **Confirmed:** yes it applies to Subtotal
- **Q3 (Business Rule):** Previously confirmed: one coupon per order. Does this still apply here, or did it change?
  - **Confirmed:** remains Same
- **Q4 (UI/State):** Previously confirmed: coupon code must remove if they add on applied product. Does this still apply here, or did it change?
  - **Confirmed:** yes remaisn same
- **Q5 (UI/State):** Is there a confirmation prompt (modal/dialog) upon clicking 'Remove', or is the coupon removed immediately?
  - **Confirmed:** no not requried
- **Q6 (UI/State):** After removal, does the checkout UI display a notification/toast confirming removal, and does the coupon input box reappear as empty and editable?
  - **Confirmed:** it can state no coupon applied
- **Q7 (Negative/Error):** What is the expected behavior and error message if the remove coupon API call fails (e.g., network error or server 500)?
  - **Confirmed:** server 500
- **Q8 (Business Rule):** If a single-use or limited-use coupon is removed before order placement, is the coupon reservation immediately released so the user can re-apply it?
  - **Confirmed:** No not requried to apply
- **Q9 (Security):** Can the 'Remove' action be triggered concurrently with 'Place Order' or repeatedly in rapid succession (double-click)?
  - **Confirmed:** No should not happend


## Clarified Rules (Gate 1 - 2026-12-31)
- **Q1 (UI/State):** Previously confirmed: user can remove or replace an already applied coupon before finalizing the order. Does this still apply here, or did it change?
  - **Confirmed:** Remains Same
- **Q2 (Business Rule):** Previously confirmed: coupon discount applies to item subtotal only. Does this still apply here, or did it change?
  - **Confirmed:** yes it applies to Subtotal
- **Q3 (Business Rule):** Previously confirmed: one coupon per order. Does this still apply here, or did it change?
  - **Confirmed:** remains Same
- **Q4 (UI/State):** Previously confirmed: coupon code must remove if they add on applied product. Does this still apply here, or did it change?
  - **Confirmed:** yes remaisn same
- **Q5 (UI/State):** Is there a confirmation prompt (modal/dialog) upon clicking 'Remove', or is the coupon removed immediately?
  - **Confirmed:** no not requried
- **Q6 (UI/State):** After removal, does the checkout UI display a notification/toast confirming removal, and does the coupon input box reappear as empty and editable?
  - **Confirmed:** it can state no coupon applied
- **Q7 (Negative/Error):** What is the expected behavior and error message if the remove coupon API call fails (e.g., network error or server 500)?
  - **Confirmed:** On HTTP 500, show a generic error message and keep the coupon applied (do not alter the order total).
- **Q8 (Business Rule):** If a single-use or limited-use coupon is removed before order placement, is the coupon reservation immediately released so the user can re-apply it?
  - **Confirmed:** When removed before checkout, release the single-use coupon so the user can re-apply it later.
- **Q9 (Security):** Can the 'Remove' action be triggered concurrently with 'Place Order' or repeatedly in rapid succession (double-click)?
  - **Confirmed:** No should not happend


## Approved Scenarios (Gate 2 - 2026-12-31)
- **SC-01** [Positive | High | REQ-1 / REQ-2 / Q5] Verify clicking 'Remove' immediately removes the applied coupon without a confirmation prompt
- **SC-02** [Positive | High | REQ-3 / Q2] Verify order subtotal and total return to the original price immediately upon coupon removal
- **SC-03** [State-Transition | Medium | Q6] Verify checkout displays 'no coupon applied' and the coupon input field resets to empty and editable after removal
- **SC-04** [State-Transition | Medium | Q1 / Q3] Verify user can replace an existing coupon by applying a new valid coupon code before checkout
- **SC-05** [State-Transition | High | Q8] Verify removing a single-use coupon releases its reservation so it can be re-applied to the order
- **SC-06** [Integration | Medium | Q4] Verify the applied coupon is automatically removed when adding an applicable product to the cart
- **SC-07** [Negative | High | Q7] Verify that on HTTP 500 remove coupon failure, a generic error message is displayed and the coupon discount remains applied
- **SC-08** [Security | High | Q9] Verify repeated rapid clicks on 'Remove' are prevented/debounced to avoid concurrent duplicate requests
- **SC-09** [Security | High | Q9] Verify triggering 'Remove' concurrently with 'Place Order' is blocked to prevent race conditions in order total
- **SC-10** [E2E | High | REQ-2 / REQ-3] Verify end-to-end checkout completes successfully at the original subtotal after applying and removing a coupon
