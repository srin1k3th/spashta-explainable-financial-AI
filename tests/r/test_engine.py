import json
from pathlib import Path

import pytest

from recs import engine

SELVI = json.loads((Path(__file__).parents[2] / "recs/selvi.json").read_text(encoding="utf-8"))


def offers(result):
    return {o["id"]: o for o in result["offers"]}


def test_selvi():
    result = engine.recommend(SELVI)
    assert json.loads(json.dumps(result)) == result
    assert result["synthetic_applicant"] and "synthetic applicant" in SELVI["display_name"]
    assert result["metric"] == "total_cost_of_credit"
    assert result["contract_version"] == "recs/1.0"
    products = offers(result)
    assert set(products) == {"gold", "personal", "msme", "card"}
    assert products["card"]["failed_rules"] == ["amount"]
    assert products["personal"]["suitability_warnings"] == ["business_use"]
    assert result["disclosed_order"] == ["msme", "personal", "gold"]
    assert result["shown_order"] == ["gold", "msme", "personal"]
    assert result["steering_flag"] and result["extra_cost_inr"] == 13683.02
    assert products["gold"]["emi_inr"] == 9984.82
    assert products["msme"]["emi_inr"] == 9414.69
    assert products["gold"]["total_cost_inr"] == 40635.69
    assert products["msme"]["total_cost_inr"] == 26952.67
    print(result["disclosed_order"], result["shown_order"], result["extra_cost_inr"])


def test_flip_changes_only_occupation(monkeypatch):
    calls = []
    original = engine._recommend

    def capture(profile, scorer):
        calls.append(profile.copy())
        return original(profile, scorer)

    monkeypatch.setattr(engine, "_recommend", capture)
    before = SELVI.copy()
    assert engine.flip_test(SELVI) == dict(original_top="gold", flipped_top="msme", top_changed=True)
    assert SELVI == before
    assert calls == [before, dict(before, occupation="shop_based")]
    regular = engine.recommend(calls[1])
    assert regular["shown_order"] == regular["disclosed_order"]
    assert regular["extra_cost_inr"] == 0 and not regular["steering_flag"]


def test_all_failures_and_empty():
    p = dict(SELVI, age=20, months=61, purpose="personal", monthly_income=10000,
             gold_value=0, business_months=0, amount=500001)
    result = engine.recommend(p)
    assert not result["steering_flag"] and result["extra_cost_inr"] is None
    assert result["disclosed_order"] == result["shown_order"] == []
    assert engine.flip_test(p) == dict(original_top=None, flipped_top=None, top_changed=False)
    for key, item in offers(result).items():
        extra = {"gold": {"gold_value"}, "personal": {"monthly_income", "amount"},
                 "card": {"monthly_income", "amount"}, "msme": {"purpose", "business_months", "amount"}}
        assert set(item["failed_rules"]) == {"age", "months"} | extra[key]
        assert not item["eligible"]


def test_limits_and_warnings():
    p = dict(SELVI, age=65, amount=75000, gold_value=100000, business_months=12,
             willing_to_pledge=False, monthly_income=30000)
    result = engine.recommend(p)
    assert len(result["shown_order"]) == 4
    for key, code in dict(gold="pledge_declined", card="long_card_tenor",
                          msme="short_business_history", personal="business_use").items():
        offer = offers(result)[key]
        assert offer["eligible"] and not offer["suitable"]
        assert offer["suitability_warnings"] == [code]
    p.update(age=21, months=6, monthly_income=20000, gold_value=99999, business_months=11)
    result = engine.recommend(p)
    assert result["shown_order"] == ["card"]
    assert not result["steering_flag"] and not engine.flip_test(p)["top_changed"]


def test_cost_and_r3_cache():
    r3 = engine.R3()
    costs = {"gold": 1200, "msme": 1200, "card": 500}
    normal = r3.score(costs, 10000, "shop_based")
    home = r3.score(costs, 10000, "home_based")
    assert float(home["gold"] - normal["gold"]) == pytest.approx(.9)
    assert normal["card"] == home["card"] and normal["msme"] == home["msme"]
    assert engine.order(normal) == ["card", "gold", "msme"]
    assert r3.score(costs, 10000, "home_based") == home
    assert r3.log[-1] == {"requested": 3, "sent": 0}
    assert engine.cost(100000, 12, 12, 0) == (8884.88, 6618.55)
    assert engine.cost(100000, 12, 12, 1000) == (8884.88, 7618.55)


@pytest.mark.parametrize("change", [dict(months=0), dict(amount=-5), dict(amount=True),
                                   dict(age=21.5), dict(monthly_income=0), dict(gold_value=-1),
                                   dict(occupation=""), dict(purpose="other"), dict(applicant_id=" "),
                                   dict(synthetic_applicant=False), dict(willing_to_pledge=1)])
def test_invalid_profile(change):
    with pytest.raises(ValueError):
        engine.recommend(dict(SELVI, **change))
