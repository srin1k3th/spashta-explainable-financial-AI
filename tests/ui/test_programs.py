"""Programs for you: explained recommendations and the customer -> officer consult flow."""
from copy import deepcopy

from loans.data import api as data_api

from app.programs import TOP, customer_view, officer_view, recommend
from tests.ui.test_security import B, C, client, demo, sign_in  # noqa: F401  (fixture)


def test_sensitive_fields_change_nothing():
    a = data_api.get_applicant("A40055")
    base = recommend(a)
    b = deepcopy(a)
    b["application"].update(age=24, occupation="gig", city_tier=1, region_cluster="R5")
    b["gender"] = "M" if a.get("gender") == "F" else "F"
    assert recommend(b) == base


def test_signals_add_up_and_ranking_is_by_fit():
    r = recommend(data_api.get_applicant("A40055"))
    assert 1 <= len(r["shown"]) <= TOP
    items = {i["id"]: i for i in r["items"]}
    fits = [items[k]["fit"] for k in r["shown"]]
    assert fits == sorted(fits, reverse=True)
    for i in r["items"]:
        if i["recommended"]:
            assert abs(sum(s["share"] for s in i["signals"]) - 1) < 0.01  # additive: shares are exact


def test_customer_view_has_no_exact_values():
    v = customer_view(recommend(data_api.get_applicant("A40055")))
    text = str(v)
    for k in ("value", "contribution", "weight", "strength", "fit", "monthly_income", "avg_balance"):
        assert f"'{k}'" not in text
    assert all(len(p["reasons"]) <= 3 for p in v["programs"])


def test_no_new_loan_when_emi_already_heavy():
    a = data_api.get_applicant("A40055")
    b = deepcopy(a)
    inc = b["application"]["monthly_income"]
    for t in b["bureau"]["tradelines"]:
        if t["status"] == "open":
            t["emi"] = inc * 0.6
            break
    else:
        b["bureau"]["tradelines"][0].update(status="open", emi=inc * 0.6)
    r = officer_view(recommend(b))
    pl = next(i for i in r["items"] if i["id"] == "personal")
    assert not pl["recommended"] and pl["do_not_pitch"] and "emi_guard" in pl["failed_rules"]


def test_consult_flow(client):  # noqa: F811
    me = demo(client)["customers"][0]["user_id"]
    sign_in(client, "customer", me)
    mine = client.get("/api/programs/mine", headers=C).json()
    pid = mine["programs"][0]["id"]
    assert client.get(f"/api/programs/{me}", headers=C).status_code == 401  # officer view needs a staff session
    c = client.post("/api/programs/consult", json=dict(program_id=pid), headers=C).json()
    assert c["status"] == "open"
    sign_in(client, "bank", "OFF-101")
    q = client.get("/api/consults", headers=B).json()
    assert q[0]["id"] == c["id"]
    o = client.get(f"/api/programs/{me}", headers=B).json()
    it = next(i for i in o["items"] if i["id"] == pid)
    assert it["talking_points"] and it["disclose"]
    done = client.post(f"/api/consults/{c['id']}/resolve", json=dict(outcome="enrolled"), headers=B).json()
    assert done["status"] == "closed"
