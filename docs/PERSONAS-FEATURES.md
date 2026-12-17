# Feature personas (v6.2)

Meena stays the hero of **D1 (loan denial)** only. Each other feature has its own persona, and their stories never cross. Every persona is a **synthetic applicant**: the people are invented, but the problems are real, with sources below. Rates and amounts marked *illustrative* are ours, chosen to demonstrate; they are not market data.

---

### Feature 2: Product recommendation, "Why this offer, not that one?"
- **The user:** **Selvi Arumugam**, 29, Coimbatore. She runs a home-based bakery that takes orders on Instagram and WhatsApp, and needs ₹2 lakh for a deck oven.
- **The trigger moment:** her lending app's top offer is a **gold loan** against her jewellery. The MSME (Mudra-type) business loan she asked about sits third, with no reason given.
- **What breaks without it:** she pledges her jewellery at a higher rate. At an *illustrative* 18% versus 12% over 24 months, she pays about **₹13,700 more** (EMI ₹9,985 vs ₹9,415), and she never learns whether her occupation pushed the business loan down.
- **The feature in action:** she taps "Why not the business loan?":
  1. Eligible: yes.
  2. Ranked lower because of two Confirmed drivers.
  3. **Steering flag:** "changing only your occupation type changes the offer" → she taps "Apply for the business loan anyway".
- **Pitch line:** *"When Selvi's app puts her jewellery up for a loan she didn't ask for, she asks 'why not the business loan?', and in 10 seconds Spashta shows her it's eligible, what ranked it lower, and that her occupation alone moved it."*
- **Real-world grounding:**
  - Women hold **68% of Mudra loans** (50 crore accounts, ₹33 lakh crore, 10 years; [PIB, Apr 2025](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/apr/doc202547535501.pdf)).
  - Yet ~**90% of women entrepreneurs** haven't used formal finance, across ~15M women-owned MSMEs ([IFC](https://pressroom.ifc.org/all/pages/PressDetail.aspx?ID=17061); older, 2014).
  - Banks' **gold loans grew over 120% year on year** (Feb–Aug 2025) to ₹3.38 lakh crore ([Business Today, citing RBI data](https://www.businesstoday.in/personal-finance/banking/story/gold-loans-surge-128-to-rs-338-lakh-crore-as-borrowers-shift-to-secured-credit-rbi-data-shows-507870-2025-12-23)). RBI had already flagged irregular gold-loan practices ([RBI circular, 30 Sep 2024](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12735)).
  - The Digital Lending Directions 2025 require multi-lender apps to show all matching offers and rank them by a disclosed metric (binding).

---

### Feature 3: Fraud detection, "Why was my payment blocked?"
- **The user:** **Irfan Qureshi**, 41, Hyderabad. He's a wholesale vegetable trader who pays farmers and agents by UPI at the 4:30 a.m. mandi.
- **The trigger moment:** he dropped his phone, and a new handset was set up last night. His ₹48,000 payment to a regular supplier is blocked; the app says only "transaction failed". The supplier won't release the stock.
- **What breaks without it:** he retries, which raises his risk score further. Then he waits for a call centre that opens at 8 a.m. He loses the morning's best stock and his place in the supplier's queue, with no idea whether he's been flagged as a fraudster.
- **The feature in action:** he taps "This was me" and verifies with an OTP.
  - The reason appears: "mainly a new device" (Confirmed driver).
  - The data check: same SIM and number as his registered device → re-scored, the payment would not have been blocked.
  - The payment is released, and the record goes to the bank's fraud desk.
- **Pitch line:** *"When Irfan's new phone gets his 4:30 a.m. mandi payment blocked, he proves it's him, and Spashta tells him why, checks the bank's data, and clears it before the stock is gone."*
- **Real-world grounding:**
  - **12.64 lakh UPI fraud incidents involving ₹981 crore in FY25** (Ministry of Finance reply in the Lok Sabha, Dec 2025; [YourStory](https://yourstory.com/2025/12/upi-frauds-peak-in-fy24-show-signs-of-decline-parliament-data), [Sansad](https://eparlib.sansad.in/bitstream/123456789/3018042/1/AU2481_5bIzKk.pdf)). That's why banks block aggressively.
  - Device and SIM changes commonly trigger UPI blocks or cooling periods, and apps often show only "transaction failed" ([Paytm](https://paytm.com/blog/payments/upi/upi-id-blocked-transaction-immediate-steps/), [BillCut](https://www.billcut.com/blogs/payment-failures-sim-change); the duration varies by bank and is unverified).
  - Industry shows customers a generic "security reasons" message and gives analysts 1–3 reason codes. We show the reason only after verification, so as not to tip off fraudsters (see the research report).

---

### Feature 4: Risk assessment, "Why was my credit limit cut?"
- **The user:** **Aravind Krishnan**, 33, Bengaluru. He's a QA engineer who changed jobs two months ago.
- **The trigger moment:** at the hospital billing counter for his father's discharge, his credit card is declined. His limit was cut from ₹2.5 lakh to ₹60,000 overnight, with only an SMS.
- **What breaks without it:** the bank's early-warning model read "salary credits stopped", because his salary now comes from a new employer under a different name, after a gap month. He spends days on calls, borrows from relatives, and his utilisation jumps, which hurts his bureau score too.
- **The feature in action:** he opens "Why was my limit cut?":
  - Confirmed driver: "regular salary credits stopped".
  - Data check: "₹1.4L monthly credits from a new employer found in your statement".
  - Re-scored: "Limit would be restored once the bank confirms your new employer."
  - A one-tap request goes to the bank with the record.
- **Pitch line:** *"When Aravind's card is declined at a hospital counter because a job change looked like lost income, Spashta shows the bank's model the salary it missed, and the limit comes back."*
- **Real-world grounding:**
  - **Credit cards were the second-largest complaint category** at RBI's Ombudsman in FY25: **50,811 complaints, up 20%** ([RBI Ombudsman Annual Report 2024-25](https://website.rbi.org.in/web/rbi/-/publications/annual-report-of-ombudsman-scheme-2024-25), via [Business Standard](https://www.business-standard.com/finance/news/rbi-ombudsman-complaints-fy25-rise-loans-credit-cards-125120101346_1.html)).
  - Limit cuts are commonly triggered by behaviour signals, and customers report cuts with little notice ([Airtel guide](https://www.airtel.in/blog/credit-card/credit-card-limit-reduced-without-notice-reasons-guide/); anecdotal).
  - **Whether RBI requires prior notice for a limit cut is unclear in public sources.** Keep it marked unverified, and check RBI's Credit Card and Debit Card Directions before claiming it.

---

**Rules for all four personas** (same as Meena):
- Each is labelled "synthetic applicant" on screen.
- Their numbers come from our synthetic data and on-site runs.
- Real statistics appear only with their source.
- Never claim a real bank, app or integration.
