"""Recommendations MUST engine. All product terms are illustrative fixtures."""
from decimal import Decimal, ROUND_HALF_UP

# Product ID -> (annual percentage, one-time fee in INR).
PRODUCTS = {"gold": (18, 1000), "personal": (16, 2000), "msme": (12, 1000), "card": (30, 500)}
PAISE = Decimal("0.01")


def _validate(p):
    if not isinstance(p, dict) or p.get("synthetic_applicant") is not True:
        raise ValueError("synthetic_applicant")
    if not isinstance(p.get("applicant_id"), str) or not p["applicant_id"].strip():
        raise ValueError("applicant_id")
    for key in ("age", "amount", "monthly_income", "months", "gold_value", "business_months"):
        minimum = 0 if key in ("age", "business_months", "gold_value") else 1
        if type(p.get(key)) is not int or p[key] < minimum:
            raise ValueError(key)
    if p.get("occupation") not in ("home_based", "shop_based", "salaried", "gig"):
        raise ValueError("occupation")
    if p.get("purpose") not in ("personal", "business"):
        raise ValueError("purpose")
    if type(p.get("willing_to_pledge")) is not bool:
        raise ValueError("willing_to_pledge")


def cost(amount, months, apr_pct, fee):
    """Monthly instalment and total cost, rounded independently at the end."""
    rate = Decimal(apr_pct) / 1200
    emi = amount * rate / (1 - (1 + rate) ** (-months))
    total = months * emi - amount + fee
    return (float(emi.quantize(PAISE, rounding=ROUND_HALF_UP)),
            float(total.quantize(PAISE, rounding=ROUND_HALF_UP)))


def _offer(key, p):
    amount, income, months = p["amount"], p["monthly_income"], p["months"]
    business = p["purpose"] == "business"
    rules = {"age": 21 <= p["age"] <= 65, "months": 6 <= months <= (24 if key == "card" else 60)}
    if key == "gold":
        rules["gold_value"] = amount * 4 <= 3 * p["gold_value"]
        warning = None if p["willing_to_pledge"] else "pledge_declined"
    elif key == "personal":
        rules.update(monthly_income=income >= 30000, amount=amount <= income * 10)
        warning = "business_use" if business else None
    elif key == "msme":
        rules.update(purpose=business, business_months=p["business_months"] >= 12, amount=amount <= 500000)
        warning = "short_business_history" if p["business_months"] < 24 else None
    else:
        rules.update(monthly_income=income >= 20000, amount=amount <= 100000)
        warning = "long_card_tenor" if months > 12 else None
    failures = [name for name, passed in rules.items() if not passed]
    apr, fee = PRODUCTS[key]
    emi, total = cost(amount, months, apr, fee)
    return dict(id=key, apr_pct=apr, fee_inr=fee, emi_inr=emi, total_cost_inr=total,
                eligible=not failures, failed_rules=failures, suitable=warning is None,
                suitability_warnings=[warning] if warning else [])


class R3:
    """Count and cache each distinct eligible product score within one audit."""

    def __init__(self):
        self.cache = {}
        self.log = []

    def score(self, costs, amount, occupation):
        results = {}
        before = len(self.cache)
        for key, total in costs.items():
            bonus = key == "gold" and occupation == "home_based"
            row = (key, total, amount, bonus)
            if row not in self.cache:
                base = -Decimal(str(total)) / amount
                self.cache[row] = base + (Decimal("0.9") if bonus else 0)
            results[key] = self.cache[row]
        self.log.append({"requested": len(results), "sent": len(self.cache) - before})
        return results


def order(scores):
    return sorted(scores, key=lambda key: (-scores[key], key))


def _recommend(profile, scorer):
    _validate(profile)
    offers = [_offer(key, profile) for key in PRODUCTS]
    costs = {o["id"]: o["total_cost_inr"] for o in offers if o["eligible"]}
    disclosed = sorted(costs, key=lambda key: (costs[key], key))
    shown = order(scorer.score(costs, profile["amount"], profile["occupation"]))
    extra = None
    if shown:
        extra = float(Decimal(str(costs[shown[0]])) - Decimal(str(costs[disclosed[0]])))
    return dict(contract_version="recs/1.0", applicant_id=profile["applicant_id"],
                synthetic_applicant=True, metric="total_cost_of_credit", amount=profile["amount"],
                months=profile["months"], offers=offers, disclosed_order=disclosed,
                shown_order=shown, steering_flag=shown != disclosed, extra_cost_inr=extra)


def recommend(profile: dict) -> dict:
    """Return all rules and both eligible orders. Exact amounts are for staff."""
    return _recommend(profile, R3())


def flip_test(profile: dict) -> dict:
    """Auditor-only occupation sensitivity check on an otherwise unchanged input."""
    scorer = R3()
    original = _recommend(profile, scorer)["shown_order"]
    alternate = "shop_based" if profile["occupation"] == "home_based" else "home_based"
    flipped = _recommend(dict(profile, occupation=alternate), scorer)["shown_order"]
    return dict(original_top=next(iter(original), None), flipped_top=next(iter(flipped), None),
                top_changed=original[:1] != flipped[:1])
