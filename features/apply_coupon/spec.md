Feature: Apply Coupon Code at Checkout
As a user, I want to enter a coupon code on the checkout page and click Apply so that I get a discount on my order total.
If the coupon is valid, show the updated price.
If invalid, show an error message.

## Clarified Rules (Gate 1 - 2026-12-31)
- **Q1 (Business Rule):** Can multiple coupons be applied to a single order (coupon stacking), or is there a limit of one coupon per order?
  - **Confirmed:** one coupon per order
- **Q2 (Validation):** Are coupon codes case-sensitive, and should leading or trailing whitespaces be automatically trimmed?
  - **Confirmed:** its case senstive
- **Q3 (Negative/Error):** What are the exact error messages for distinct failure states (e.g., code does not exist, expired code, minimum order value not met, usage limit reached)?
  - **Confirmed:** expired code
- **Q4 (UI/State):** Can a user remove or replace an already applied coupon before finalizing the order?
  - **Confirmed:** yes
- **Q5 (Business Rule):** Does the coupon discount apply to item subtotal only, or can it also apply to taxes and shipping fees?
  - **Confirmed:** item subtotal
- **Q6 (UI/State):** What happens if the cart items or quantities change after a coupon has already been applied?
  - **Confirmed:** coupon code must remoe if they add on applied product
- **Q7 (Validation):** What is the expected behavior if a user clicks 'Apply' with an empty coupon input field?
  - **Confirmed:** it will throw error please enter valid coupin code
- **Q8 (Security):** Is rate limiting implemented on the 'Apply' action to prevent brute-force coupon enumeration?
  - **Confirmed:** no


## Approved Scenarios (Gate 2 - 2026-12-31)
- **SC-01** [Positive | High | REQ-1 / REQ-2 / REQ-3 / Q5] Apply a valid coupon code and verify discount applies to item subtotal and updates order total
- **SC-02** [Negative | High | REQ-4 / Q3] Enter an expired coupon code and verify error message 'expired code' is displayed
- **SC-03** [Negative | High | REQ-4 / Q7] Click Apply with an empty coupon input field and verify error 'please enter valid coupin code'
- **SC-04** [Negative | Medium | REQ-4 / Q2] Enter a valid coupon with altered letter casing and verify rejection due to case sensitivity
- **SC-05** [Negative | High | REQ-1 / Q1] Attempt to apply a second coupon code while one is already applied to verify limit of one coupon per order
- **SC-06** [Boundary | Medium | REQ-1 / Q2] Enter a valid coupon with leading or trailing whitespace to verify whether whitespace is rejected under case sensitivity
- **SC-07** [State-Transition | High | REQ-4 / Q4] Remove an applied coupon before finalizing order and verify order total reverts to original subtotal
- **SC-08** [State-Transition | High | REQ-1 / Q4] Replace an already applied coupon with a different valid coupon and verify updated discount
- **SC-09** [State-Transition | High | REQ-1 / Q6] Modify cart by adding to the applied product and verify the applied coupon code is automatically removed
- **SC-10** [Integration | Medium | REQ-2] Click Apply button repeatedly in rapid succession and verify idempotency with no duplicate discount applied
- **SC-11** [Regression | High | REQ-3 / Q5] Verify taxes and shipping fees remain unaffected when coupon discount is applied to item subtotal
- **SC-12** [Regression | Medium | REQ-1] Complete checkout flow without entering a coupon code to ensure baseline order total calculation is unchanged
- **SC-13** [E2E | High | REQ-1 / REQ-3] Apply a valid coupon at checkout, verify updated order total, and complete order placement successfully
- **SC-14** [Security | Medium | REQ-1] Enter script tags and SQL injection payloads into coupon input to verify input sanitization and safe rejection
