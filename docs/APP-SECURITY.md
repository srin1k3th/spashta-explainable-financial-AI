# Security and online application: ideas and what we build (UI lane, H8 onward)

Prompted by the review on 17 Dec: "more on security" and "proper online application integration",
plus "look at existing netbanking websites for details". Synthetic data was accepted as fine.

## What real Indian netbanking flows do (looked at 17 Dec, public pages only)

- **SBI YONO pre-approved personal loan:** PAN and date of birth checked, tenure and amount chosen,
  terms accepted and confirmed with an OTP, money credited. No documents for pre-approved customers.
- **HDFC Bank online personal loan:** registered mobile number verified by OTP, then date of birth,
  PAN and source of income; a separate, unticked consent checkbox for processing personal data
  (consent can be withdrawn later); Aadhaar e-KYC by OTP; digital signature by Aadhaar OTP marks
  the point of formal submission.
- **RBI Digital Lending Directions, 2025 (8 May 2025):** a Key Fact Statement (KFS) with the
  all-in APR before the borrower signs; a cooling-off period in which the borrower can exit by
  repaying principal and proportionate APR (commentaries disagree on the minimum days, so we show
  the synthetic bank's own setting and claim no figure for RBI).
- **RBI authentication framework for digital payments (25 Sep 2025, in force 1 Apr 2026):** at least
  two distinct factors, one of them dynamic; extra risk-based checks allowed; SMS OTP still allowed.
- **Common netbanking practice:** last sign-in shown on the home screen, idle sign-out, masked mobile
  numbers, "never share your OTP" warnings, account lock after repeated wrong passwords.

## Ideas taken from other branches

- `shap` branch: model file hash checked against its manifest before serving (`api/credit.py`);
  audience-specific projections (`engine/errors/disclosure.py`); bounded recourse search over
  actionable fields only (`engine/recourse/grid.py`); evidence-matched corrections
  (`engine/recourse/verification.py`).
- `lane/l-core` / `main`: the hash-linked record, schema-validated source records
  (`app/application_input.py`).

## Gaps we found in our own app (before this change)

1. No sign-in: anyone could open any screen.
2. Roles came from the browser: `?role=auditor` gave anyone the auditor view.
3. Any customer could read another customer's decision by changing the ID in the URL.
4. No CSRF protection, no security headers, no record of which staff member looked at what.
5. No customer-side way to apply for a loan; applications only came from the bank console.

## What we build

**Security**
- Separate sign-in for the customer app and the bank console (two cookies, so the stage view can
  show both side by side): ID + password, then a 6-digit one-time code (two factors, one dynamic).
  Codes are random, stored hashed, expire in 3 minutes, allow 3 tries. In the demo the code is shown
  on screen as a simulated text message; no SMS is sent.
- Passwords hashed with PBKDF2-SHA256; 5 wrong passwords lock the account for 15 minutes.
- Sessions: random token in an HttpOnly, SameSite=Strict cookie, stored hashed server-side; idle
  sign-out (customer 10 min, staff 15 min) and a 12-hour cap; last sign-in shown.
- Role and identity come from the session, never the request. A customer can only reach their own
  record; staff may ask for a lower disclosure level (to preview the customer view), never a higher one.
- State-changing requests must carry a custom header (CSRF guard); security headers on every response
  (CSP, no framing outside our own pages, nosniff, no referrer, no-store on the API).
- Access log: every staff view of a decision, model input or ticket action is logged with who and
  when; auditors see it in the console. Sign-in history shown to the customer.
- Model integrity: the bank model's file hash is checked against its training manifest; on a mismatch
  the server refuses to decide.

**Online application (customer app)**
1. Details prefilled from the bank's record; sensitive fields (age, occupation, city, region) are shown
   but cannot be edited here.
2. Amount and tenure with a live quote: EMI, all-in APR (fee included), total interest, total repayable.
3. Consents, each unticked, each with its purpose: fetch my credit record; read my bank statement
   summary (used for the score and to check the credit record for mistakes); process my data for this
   application. Optional: updates in my language. Each consent is stored with time and wording version
   and can be withdrawn.
4. Review and sign with a one-time code; application reference issued; instant decision.
5. Approved: Key Fact Statement, accept with a one-time code, cooling-off end date shown (simulated:
   no money moves). Declined: straight to the tested reasons and "what can I do".
6. Bank console: a list of online applications with consent status and outcome.
