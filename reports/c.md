# Lane C: Build Reports

Last break: (time)

Append each Build Brief summary, Checkpoint and Build Report below, newest last.

## Three-PC LAN demo

The LAN entry point uses the existing 19-input stack from `shap`. One host serves role-authenticated monitor, applicant, and banker routes. The WebSocket hub sends a role-filtered snapshot on connection and on state changes. SQLite keeps the active model, per-application revisions and the hash-linked event history. Applicant notes and decisions are visible to the applicant who filed the case and to the banker. Exact explanation terms are available to the monitor and banker.

The monitor starts the seeded five-fold stack fit in a background worker. Training publishes measured milestones through ONNX export, native probability comparison, calibration, and selection of 20 weighted references. Scoring is queued on a separate worker and pins the active model. Both explanation methods recompute the derived repayment burden. KernelSHAP reports actual coalition and model-row counts, baseline, runtime, and signed contributions. LIME reports actual perturbations, runtime, condition weights, local estimate, signed error and weighted R². The interface compares the top five fields by absolute weight. The banker can approve, reject, accept or dismiss a dispute, and review later revisions.

The full Python suite passed 26 tests. Three Chrome sessions on one host exercised the UI through its Wi-Fi IP, including training, submit, reject, dispute, accept, rescore, approve, and a forced reconnect without reload. A measured run fit 40,000 records in 3.85 s and had a held-out ROC AUC of 0.6242 and ONNX parity error of 2.55 × 10⁻⁷. The original and corrected examples scored 8.24% and 5.90%. Each used 512 SHAP coalitions, 10,261 SHAP model rows, and 2,000 LIME model rows. Original SHAP and LIME ran in 20.4 ms and 46.5 ms. The rescore ran in 17.3 ms and 19.5 ms. Both top-five comparisons shared two features. Physical testing on three separate PCs remains unverified.

The LAN server is `api.lan:configured_app`. Model fitting and diagnostics are in `fixtures/train_stack.py`, `api/credit.py`, and `api/explanations.py`. Use `docs/RUN-LAN.md` to start the demo and `tests/v0/test_lan.py` for the integration check. Implementation commits are `26935ce` and `765007b`.

## Main-1 applicant and banker features

Ported the loan and banker workflows from `main-1` at `0d075a7` into the LAN screens. The applicant can choose a synthetic record, quote terms, compare offers, give and withdraw versioned consent, sign and accept by simulated code, use the Key Fact Statement, check an evidence correction on the recorded model, and send a PDF-backed dispute. The banker can search and filter the queue, create or re-score synthetic cases, request document references, apply supported corrections, and review consultations. The six program rules and offer ranking follow the main-1 engines; program explanations keep sensitive fields out.

The stack remains the live scorer, and banker approval remains final. The banker risk book and reports use the stack's own held-out split. The report measures calibration, explanation repeatability and agreement, offer steering and a separate logistic challenger. Model artifacts are archived by hash for replay. Role passcodes, signing codes, idle sessions, access history and an auditor view protect the synthetic workflow.

All 26 Python tests passed. A three-session Chrome run exercised quotes, offer comparison, Tamil switching, signing, the evidence PDF, recorded-model what-if, document requests, correction and re-score, approval, acceptance, consultation, risk book, per-case model comparison, replay, and the audit-copy test. The live Wi-Fi demo on port 8766 continued running from the previous checkout during this work. Fraud has no connected engine on the source branch and is outside this port.

## Account sign-in, banker console and live payment review

Account sign-in has a password step and a browser-bound simulated OTP. Tests cover unauthenticated access, code replay, account isolation, and payment release only after customer confirmation. The banker console uses a screenshot-inspired sidebar with dedicated sections, decision metrics, hash-linked records, and a fraud queue. All three screens display recent WebSocket updates and recover state on reconnect. Applicant inputs and the live loan ensemble continue to use the existing schema and workflow.

Payment review records the actual synthetic rule outcomes for amount, new recipient, new device and payment frequency. The customer can confirm with a transaction code or report an unfamiliar payment. Bankers can release confirmed payments or block suspicious ones. Actions are recorded and published by role. No bank or real payment service is connected.

The full suite passed 27 tests. Three Chrome sessions passed OTP sign-in, loan submission and approval, fraud hold, confirmation and release, reconnect, and a mobile-width banker console check.

## Customer loan review and explanations

The customer confirmation dialog groups monthly and total repayments above the cost breakdown. Consent rows align large checkboxes to the first line of their labels and use the full row as the click target. The dialog names the confirmation-code step when it opens.

Declined applications show the explanation and supported record differences in plain language. Record comparisons label the original entry and the suggested correction. The customer can download the correction letter and open the bank review form from the same application. The interface uses the existing decision reasons and evidence findings and adds English and Tamil copy in `api/lan_ui`. No model calls or scoring changes were added.

All 27 Python tests passed. The browser check tested the review at 320, 390 and 900 CSS pixels, signed a loan, forced a reconnect, and checked the declined decision, evidence labels, PDF link and review form. Testing used Chrome on one Mac. Implementation commit `4364f13`.

## Plain-language decline explanations

The applicant sees the distinction between the bank’s decision and the automated check. A flagged repayment term shows the requested amount and duration and the actual results of any checks at the same amount. The credit record section explains whether the suggested correction passed the automated check. The copy uses existing role-scoped scenario results and adds no scoring calls.

The three-session Chrome check reproduced a ₹9,50,000 request over 12 months and verified the results for 24, 36, 48 and 60 months and the unchanged automated outcome after the record correction. It also exercised reconnect, the bank review form, and the PDF link at phone and desktop widths. Implementation commit `6291d0d`.

## Correction-letter download

The PDF download now appears as an outlined action inside the applicable credit record comparison. The same document endpoint serves the file. Chrome verified the layout at 320, 390 and 900 CSS pixels, the Tamil label and a keyboard download of a valid PDF. Implementation commit `8db76ea`.

## Banker review priorities

The console keeps its sidebar and workbench layout. The overview links to decision-ready applications, open grievances and held or reviewed payments. The workbench shows the recorded bank decision separately from the model signal. It presents default estimate, cutoff and repayment burden before the decision controls and calls out record discrepancies, including whether the tested correction changed the recommendation. Supported drivers and detailed SHAP/LIME views use the existing explanations. The fraud and grievance queues show action status, prioritize open items and keep resolved outcomes visible.

All 27 Python tests passed. The three-session Chrome check covered queue navigation, review evidence and diagnostics, rejection, a customer dispute and banker payment blocking with customer-side synchronization. A desktop scroll check and 320, 390 and 1024 pixel checks passed. Implementation commit `c9f23ed`.

## Compact banker console

The banker section navigation runs horizontally below the masthead. Page actions sit beside the heading, and the workbench uses the width freed by the former sidebar. Score, evidence, payment and decision-status elements use neutral styling while retaining their text labels.

Chrome checks covered widths from 320 to 1440 pixels, including all 11 navigation links fitting at 1440 and reaching the last section by scrolling at 320. The three-session check exercised banker sign-out and sign-in, loan review, dispute and payment updates. Implementation commit `5b59bb0`.

## Named applicant profiles

The customer heading shows the selected synthetic applicant with an initial and a visible profile selector. The name appears on the form, signing screens and saved case beside its reference. Reloading restores the most recently submitted demo profile. Bankers can see applicant names in the queue, workbench and online applications, and search the queue by name. The UI uses the existing fixture values saved on each application.

All 27 Python tests passed. Three Chrome sessions switched between demo profiles, signed separate Meena and Arjun cases, verified their names in both roles and reloaded Arjun’s profile. A separate browser check found Arjun using a case-insensitive name search and opened the matching case reference. Implementation commit `bd7b389`.

## Named email sign-in and a shared LAN passcode

The primary applicant account accepts a configured email alias. The alias retains the existing account and its applications. A configured name appears on the profile and application, and the old applicant label was removed. A six-digit shared passcode is available as a LAN demo setting. Applicant sign-in still requires its simulated one-time code.

All 28 Python tests passed. A three-session Chrome check on a database copy verified the new sign-ins, applicant OTP, saved applications and display name. Implementation commit `1b12480`.

## Applicant form alignment

The profile dropdown and Sign out share a row on desktop and mobile. The dropdown keeps its accessible name while the visible label is hidden. Loan cost details follow the form fields, and the offer checkbox aligns with its label and the gold-value field.

Chrome checks covered five widths from 320 to 1440 pixels, the Tamil dropdown label, live quote updates, the cost breakdown position, invalid inputs and opening the gold-backed offer comparison. Implementation commit `fd6d971`.

## Applicant profile switching

The applicant screen now shows one profile identity. Changing the selection updates the name, initial and loan details, and starts a new draft if the customer was editing a saved application. Browser checks covered switching profiles, reviewing a quote and responsive alignment.

## Applicant and banker dispute conversation

Dispute history now appears as a conversation with sender labels and timestamps. Both sides can reply while a dispute is active. Banker decisions still use the review controls and appear in the thread. A browser check against a database copy sent messages in both directions and confirmed they appeared on the other screen through the existing WebSocket.

## Dispute conversation reset

The applicant and banker threads show an empty state when no messages are present. An active dispute still accepts replies, and the grievance queue displays a dash for an empty note. The LAN maintenance operation backs up the database and clears only the message fields in current and archived dispute threads. It compares each case before and after to verify that application data, decisions and dispute statuses are preserved. Audit records are retained.
