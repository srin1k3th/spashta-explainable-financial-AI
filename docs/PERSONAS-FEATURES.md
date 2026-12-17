# Flow personas (final build)

There is one persona per flow, and their stories never cross. Every persona is a **synthetic applicant**: the people are invented, but the problems are real, with sources below. Amounts and rates marked *illustrative* are ours; their on-screen values come from our synthetic data and on-site runs.

---

### Flow 1: Loans (the hero). "A wrong entry caused this denial"
- **The user:** **Meena**, a tailor in Chennai, denied a loan by "Bank X" (M1).
- **The trigger moment:** the denial gives "repayment history" as the reason.
- **What breaks without it:** the late payment behind that reason never happened; her bank statement shows the EMI was paid. Without help she never finds the error, and she's denied again by the next lender that pulls the same report.
- **The feature in action:**
  1. The reason is a Confirmed driver (the model used it).
  2. The error check shows that her statement contradicts the bureau entry.
  3. Re-scored with the corrected entry, she would be approved.
  4. A correction packet is pre-filled as a **draft**, with the RBI clock.
- **Pitch line:** see the 90-second spine in `docs/SCOPE.md` §8.
- **Real-world grounding:**
  - About 22.9 lakh complaints were logged with CIBIL in FY25, about 17.1 lakh of them traced to lenders' data (*verify*).
  - RBI's Oct 2023 circular sets ₹100/day compensation after 30 days (*verify*).
  - 13.34 lakh complaints reached RBI's ombudsman system in FY25, 29.25% of them about loans ([RBI Ombudsman Annual Report 2024-25](https://website.rbi.org.in/web/rbi/-/publications/annual-report-of-ombudsman-scheme-2024-25)).

---

### Flow 2: Recommendations. "Why this offer and not that one?"
- **The user:** **Selvi Arumugam**, 29, Coimbatore. She runs a home-based bakery that takes orders on Instagram and WhatsApp, and needs ₹2 lakh for a deck oven.
- **The trigger moment:** her lending app shows a **gold loan** against her jewellery first. The MSME (Mudra-type) business loan she asked about, and qualifies for, is lower down. Behind the scenes the platform's ranker is fixture R3.
- **What breaks without it:** she pledges her jewellery at a higher rate. At an *illustrative* 18% versus 12% over 24 months, she pays about **₹13,700 more** (EMI ₹9,985 vs ₹9,415). She can't tell that the order departs from the app's own disclosed metric.
- **The feature in action:**
  1. **Eligibility:** she qualifies for both loans (any failed rule is shown).
  2. **Disclosed ranking:** ranked by total cost of credit, the business loan is cheapest. "The offer shown first costs ₹Y more than the cheapest you qualify for."
  3. **Flip test:** change only her occupation type and re-rank. Does the top offer change?
  4. **Her choices:** "Show me the cheapest offer I qualify for", or "Apply for the business loan anyway".
- **Pitch line:** *"Selvi's app was supposed to rank offers by a disclosed metric, but the gold loan it showed first costs ₹Y more than the business loan she qualified for. We show her the cheapest option and flag the ranking."*
- **Real-world grounding:**
  - Women hold **68% of Mudra loans**: 50 crore accounts and ₹33 lakh crore over 10 years ([PIB, Apr 2025](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/apr/doc202547535501.pdf)).
  - About **90% of women entrepreneurs** haven't used formal finance, across about 15M women-owned MSMEs ([IFC](https://pressroom.ifc.org/all/pages/PressDetail.aspx?ID=17061); the figure is from 2014).
  - Banks' **gold loans grew over 120% year on year** (Feb–Aug 2025) to ₹3.38 lakh crore ([Business Today, citing RBI data](https://www.businesstoday.in/personal-finance/banking/story/gold-loans-surge-128-to-rs-338-lakh-crore-as-borrowers-shift-to-secured-credit-rbi-data-shows-507870-2025-12-23)).
  - RBI had already flagged irregular gold-loan practices ([RBI circular, 30 Sep 2024](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12735)).
  - The Digital Lending Directions 2025 require multi-lender apps to show all matching offers, ranked by a pre-disclosed metric (binding).
  - **Never say steering is proven.** The mortgage-steering settlements (Countrywide 2011, Wells Fargo 2012) are background only, and did not involve algorithms.

---

### Flow 3: Fraud. "Why was my payment blocked?"
- **The user:** **Irfan Qureshi**, 41, Hyderabad. He's a wholesale vegetable trader who pays farmers and agents by UPI at the 4:30 a.m. market.
- **The trigger moment:** his genuine **₹48,000 transfer to a new wholesale supplier** is blocked. The app says only "transaction failed", and the supplier won't release the stock.
- **What breaks without it:** retrying raises his risk score further, and the call centre doesn't open until 8 a.m. He loses the morning's best stock, without knowing whether he's been marked as a fraudster.
- **The feature in action:**
  1. Before verification he sees only "we paused this payment to protect you".
  2. He taps "This was me" and enters a simulated OTP.
  3. Up to 2 plain reasons, against his own last 30 days: "₹48,000 to a payee you've never paid; your usual is under ₹5,000."
  4. The payment is released, and the analyst console shows the full, tested reasons.
  5. If it *wasn't* him: a report draft and the liability clock.
- **Pitch line:** *"Irfan's ₹48,000 payment to a new supplier was blocked. After he confirms it was him, we tell him why, in his language, and release it. The analyst sees the full, tested reasons."*
- **Real-world grounding:**
  - **12.64 lakh UPI fraud incidents involving ₹981 crore in FY25** (Ministry of Finance reply in the Lok Sabha, Dec 2025; [YourStory](https://yourstory.com/2025/12/upi-frauds-peak-in-fy24-show-signs-of-decline-parliament-data), [Sansad](https://eparlib.sansad.in/bitstream/123456789/3018042/1/AU2481_5bIzKk.pdf)). That's why banks block aggressively.
  - Apps often show only "transaction failed" on a blocked UPI payment ([Paytm](https://paytm.com/blog/payments/upi/upi-id-blocked-transaction-immediate-steps/), [BillCut](https://www.billcut.com/blogs/payment-failures-sim-change)).
  - RBI's 2017 customer-liability circular: zero liability if reported within 3 working days (*verify*).
- **Open decision (language):** the screens are English and Tamil, but a Hyderabad trader would more likely read Telugu or Urdu. Default: move Irfan to Chennai's Koyambedu wholesale market, so the Tamil screen is natural. Alternatively, keep Hyderabad and show his screen in English.

---

**Rules for all three personas:**
- Each is labelled "synthetic applicant" on screen.
- Their numbers come from our synthetic data and on-site runs.
- Real statistics appear only with their source.
- Never claim a real bank, app, bureau, NPCI or integration.
