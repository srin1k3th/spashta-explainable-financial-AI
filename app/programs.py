"""Programs for you: explained recommendations of the bank's loan, deposit and card programs.

Use case (17 Dec review): a customer sees a program suggested on their profile and asks a bank officer
about it. The officer needs to know why it was suggested for this profile, so they can explain it
honestly, and when not to push it.

Method, in the same spirit as the loans engine:
- Eligibility rules first (hard blocks, shown as "why not").
- A disclosed, additive fit score per program: each signal has a weight and a strength in [0, 1]
  computed from the customer's own record. Additive means each signal's share is exact, not estimated.
- Each signal is tested: set it to zero and re-rank. It is "confirmed" only if the program would then
  drop out of the customer's top 3 (or lose first place, for the top program).
- A suitability guard: no new loan is suggested when existing instalments already take half the income.
- Sensitive fields (age, occupation, city tier, region, gender) are never read here.

Customers see ranges and plain reasons; officers see exact values, every signal's contribution,
talking points, what to disclose and when not to pitch. All programs and rates are synthetic.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app import security as S
from app import store

router = APIRouter()
SENSITIVE = {"age", "occupation", "city_tier", "region_cluster", "gender"}
TOP = 3


def ramp(x: float, lo: float, hi: float) -> float:
    """0 at lo, 1 at hi (works for falling ramps when lo > hi)."""
    if lo == hi:
        return float(x >= hi)
    v = (x - lo) / (hi - lo)
    return max(0.0, min(1.0, v))


def profile(a: dict) -> dict:
    """Non-sensitive facts from the customer's own record."""
    from loans.core.features import to_model_row
    r = to_model_row(a)
    open_lines = [t for t in a["bureau"]["tradelines"] if t["status"] == "open"]
    emi = sum(t.get("emi") or 0 for t in open_lines)
    inc = max(1.0, float(r["monthly_income"]))
    return dict(monthly_income=inc, avg_balance=float(r["avg_monthly_balance"]),
                balance_months=float(r["avg_monthly_balance"]) / inc, regularity=float(r["income_regularity"]),
                bounces=int(r["emi_bounces_6m"]), relationship_months=int(r["months_with_lender"]),
                vintage_months=int(r["credit_vintage_months"]), dpd=float(r["max_dpd_12m"]),
                active_loans=int(r["active_loans"]), card_util=float(r["card_utilisation_pct"]),
                enquiries=int(r["enquiries_6m"]), existing_emi=emi, emi_share=emi / inc,
                surplus=max(0.0, inc - emi), surplus_share=max(0.0, 1 - emi / inc))


@dataclass
class Signal:
    id: str
    weight: float
    strength: callable          # profile -> [0, 1]
    value: callable             # profile -> exact value shown to officers
    unit: str = ""


@dataclass
class Program:
    id: str
    kind: str                   # deposit | loan | card
    terms: dict
    signals: list
    rules: list = field(default_factory=list)  # (rule_id, profile -> bool passes)
    is_credit: bool = False
    core: tuple = ()            # at least one of these signals must be present for the program to fit at all


P = profile  # for readability below
PROGRAMS = [
    Program("rd_saver", "deposit", dict(rate_pct=6.8, min_monthly_inr=500, months=(6, 60), lock_in="Missed instalments pause, not penalised"),
            [Signal("regular_income", 2.0, lambda p: ramp(p["regularity"], .5, .9), lambda p: round(p["regularity"], 2)),
             Signal("monthly_surplus", 2.0, lambda p: ramp(p["surplus_share"], .3, .7), lambda p: f"{round(p['surplus_share'] * 100)}% of income"),
             Signal("thin_buffer", 1.5, lambda p: ramp(p["balance_months"], 2.0, 0.5), lambda p: round(p["balance_months"], 1), "months of income")],
            [("min_income", lambda p: p["monthly_income"] >= 5000)], core=("monthly_surplus",)),
    Program("fd", "deposit", dict(rate_pct=7.1, min_inr=10000, months=(12, 60), lock_in="Early withdrawal: 1% lower rate"),
            [Signal("idle_balance", 3.0, lambda p: ramp(p["balance_months"], 1.5, 4.0), lambda p: round(p["balance_months"], 1), "months of income"),
             Signal("low_debt", 1.5, lambda p: ramp(p["emi_share"], .4, .1), lambda p: f"{round(p['emi_share'] * 100)}% of income"),
             Signal("long_relationship", 1.0, lambda p: ramp(p["relationship_months"], 12, 60), lambda p: p["relationship_months"], "months")],
            [("min_balance", lambda p: p["avg_balance"] >= 10000)], core=("idle_balance",)),
    Program("credit_builder_card", "card", dict(limit="80% of a linked fixed deposit", fee_inr=0, rate_pct=30),
            [Signal("thin_file", 2.5, lambda p: ramp(p["vintage_months"], 24, 6), lambda p: p["vintage_months"], "months of credit history"),
             Signal("past_late_payment", 1.5, lambda p: ramp(p["dpd"], 0, 2), lambda p: p["dpd"]),
             Signal("can_pledge", 1.0, lambda p: ramp(p["avg_balance"], 5000, 25000), lambda p: round(p["avg_balance"]), "INR")],
            [("min_balance", lambda p: p["avg_balance"] >= 5000)], is_credit=True, core=("thin_file", "past_late_payment")),
    Program("personal", "loan", dict(rate_pct=16, fee_inr=2000, amount_inr=(25000, 1000000)),
            [Signal("regular_income", 2.0, lambda p: ramp(p["regularity"], .6, .95), lambda p: round(p["regularity"], 2)),
             Signal("clean_repayment", 2.0, lambda p: 1.0 if p["dpd"] == 0 and p["bounces"] == 0 else 0.0, lambda p: f"{int(p['dpd'])} late / {p['bounces']} bounces"),
             Signal("room_for_emi", 2.0, lambda p: ramp(p["emi_share"], .4, .1), lambda p: f"{round(p['emi_share'] * 100)}% of income"),
             Signal("few_enquiries", 1.0, lambda p: ramp(p["enquiries"], 4, 0), lambda p: p["enquiries"])],
            [("no_recent_default", lambda p: p["dpd"] < 3)], is_credit=True, core=("room_for_emi",)),
    Program("gold", "loan", dict(rate_pct=18, fee_inr=1000, ltv="up to 75% of gold value"),
            [Signal("needs_quick_credit", 1.5, lambda p: ramp(p["enquiries"], 1, 4), lambda p: p["enquiries"], "recent enquiries"),
             Signal("thin_file", 1.5, lambda p: ramp(p["vintage_months"], 24, 6), lambda p: p["vintage_months"], "months of credit history"),
             Signal("past_late_payment", 1.0, lambda p: ramp(p["dpd"], 0, 2), lambda p: p["dpd"])],
            [], is_credit=True, core=("thin_file", "past_late_payment")),
    Program("consolidation", "loan", dict(rate_pct=14, fee_inr=1500, note="Replaces several loans with one EMI"),
            [Signal("many_loans", 2.5, lambda p: ramp(p["active_loans"], 1, 4), lambda p: p["active_loans"], "open loans"),
             Signal("high_card_use", 2.0, lambda p: ramp(p["card_util"], 40, 90), lambda p: round(p["card_util"]), "% of card limit"),
             Signal("heavy_emi", 1.5, lambda p: ramp(p["emi_share"], .3, .6), lambda p: f"{round(p['emi_share'] * 100)}% of income")],
            [("has_loans", lambda p: p["active_loans"] >= 2), ("no_recent_default", lambda p: p["dpd"] < 3)], is_credit=True,
            core=("many_loans", "high_card_use")),
]
BY_ID = {p.id: p for p in PROGRAMS}
GUARD_EMI_SHARE = 0.5  # no new loan when instalments already take half the income (consolidation excepted)


def _scores(p: dict, drop: tuple[str, str] | None = None) -> dict:
    """Fit in [0, 1]: weighted signal strength over the program's maximum. Zero without a core signal."""
    out = {}
    for prog in PROGRAMS:
        st = {s.id: (0.0 if drop == (prog.id, s.id) else s.strength(p)) for s in prog.signals}
        if prog.core and not any(st[c] > 0 for c in prog.core):
            out[prog.id] = 0.0
            continue
        out[prog.id] = sum(s.weight * st[s.id] for s in prog.signals) / sum(s.weight for s in prog.signals)
    return out


def _eligible(prog: Program, p: dict) -> list[str]:
    failed = [rid for rid, ok in prog.rules if not ok(p)]
    if prog.kind == "loan" and prog.id != "consolidation" and p["emi_share"] >= GUARD_EMI_SHARE:
        failed.append("emi_guard")
    return failed


def _rank(scores: dict, eligible: set) -> list[str]:
    return sorted([k for k in scores if k in eligible], key=lambda k: (-scores[k], k))


def recommend(a: dict) -> dict:
    p = profile(a)
    eligible = {prog.id for prog in PROGRAMS if not _eligible(prog, p)}
    scores = _scores(p)
    order = _rank(scores, eligible)
    shown = [k for k in order if scores[k] > 0][:TOP]
    items = []
    for prog in PROGRAMS:
        pid = prog.id
        total = scores[pid] * sum(s.weight for s in prog.signals)
        sig = []
        for s in prog.signals:
            c = s.weight * s.strength(p)
            # deletion test: zero this signal, re-rank
            alt = _rank(_scores(p, drop=(pid, s.id)), eligible)
            alt_shown = [k for k in alt if _scores(p, drop=(pid, s.id))[k] > 0][:TOP]
            if pid in shown:
                rank_now = shown.index(pid)
                confirmed = pid not in alt_shown or (rank_now == 0 and alt_shown and alt_shown[0] != pid)
            else:
                confirmed = False
            sig.append(dict(id=s.id, weight=s.weight, strength=round(s.strength(p), 3), contribution=round(c, 3),
                            share=round(c / total, 3) if total > 0 else 0.0, value=s.value(p), unit=s.unit,
                            confirmed=bool(confirmed and c > 0)))
        sig.sort(key=lambda x: -x["contribution"])
        items.append(dict(id=pid, kind=prog.kind, terms=prog.terms, fit=round(scores[pid], 3), core=list(prog.core),
                          eligible=pid in eligible, failed_rules=_eligible(prog, p), recommended=pid in shown,
                          rank=shown.index(pid) + 1 if pid in shown else None, signals=sig))
    return dict(profile=p, shown=shown, items=items, method=dict(
        score="fit = sum of weight x strength over the disclosed signals, divided by the program's maximum; "
              "zero unless one of the program's core signals is present", top=TOP,
        test="a signal is confirmed if zeroing it drops the program out of the top 3 (or from first place)",
        guard=f"no new loan when existing instalments take {int(GUARD_EMI_SHARE * 100)}% or more of income",
        never_used=sorted(SENSITIVE)))


# ------------------------------------------------------------------ views
def _bucket(sid: str, p: dict) -> str:
    """Range shown to the customer instead of the exact value."""
    if sid in ("idle_balance", "thin_buffer"):
        m = p["balance_months"]
        return "under_1" if m < 1 else "1_3" if m < 3 else "over_3"
    if sid in ("monthly_surplus", "room_for_emi", "low_debt", "heavy_emi"):
        s = p["emi_share"]
        return "under_20" if s < .2 else "20_40" if s < .4 else "over_40"
    return ""


def customer_view(r: dict) -> dict:
    p = r["profile"]
    out = []
    for it in r["items"]:
        if not it["recommended"]:
            continue
        reasons = [dict(id=s["id"], confirmed=s["confirmed"], share=round(s["share"], 1), bucket=_bucket(s["id"], p))
                   for s in it["signals"] if s["contribution"] > 0][:3]
        out.append(dict(id=it["id"], kind=it["kind"], rank=it["rank"], terms=it["terms"], reasons=reasons))
    out.sort(key=lambda x: x["rank"])
    return dict(programs=out, method=dict(top=TOP, never_used=r["method"]["never_used"]))


TALK = {  # officer talking points, filled with the customer's own numbers
    "regular_income": "Your income arrives regularly ({v} regularity score), so a fixed monthly commitment fits your pattern.",
    "monthly_surplus": "After your current instalments, about {pct} of your income is left each month.",
    "thin_buffer": "Your usual balance covers about {v} months of income; a steady saving habit builds a cushion for emergencies.",
    "idle_balance": "You usually keep about {v} months of income in your account, which earns little in savings.",
    "low_debt": "Your instalments take only {pct} of your income.",
    "long_relationship": "You have banked with us for {v} months.",
    "thin_file": "Your credit history is {v} months long; a card used lightly and repaid on time builds it.",
    "past_late_payment": "There is a late payment in the last year; a secured product rebuilds the record with low risk to you.",
    "can_pledge": "Your balance (about ₹{v}) is enough to open the deposit that backs the card.",
    "clean_repayment": "No late payments or bounced instalments in your record.",
    "room_for_emi": "Your current instalments take {pct} of your income, leaving room for another.",
    "few_enquiries": "Few recent loan enquiries ({v} in 6 months).",
    "needs_quick_credit": "You have looked for credit {v} times recently; a gold loan is quick and needs no credit history.",
    "many_loans": "You have {v} open loans; one instalment is simpler to manage and can cost less.",
    "high_card_use": "Your cards are {v}% used; card interest is usually the costliest debt.",
    "heavy_emi": "Instalments take {pct} of your income; consolidating can lower the monthly amount.",
}
DISCLOSE = {
    "rd_saver": ["Rate is fixed for the term", "Missed instalments pause the plan; no penalty in this program"],
    "fd": ["Early withdrawal earns 1% less", "Interest is taxable"],
    "credit_builder_card": ["Needs a linked deposit; the limit is 80% of it", "Interest on unpaid balance is high (30% a year)"],
    "personal": ["All-in rate includes the ₹2,000 fee: show the Key Fact Statement", "Cooling-off period applies"],
    "gold": ["Gold is pledged and can be auctioned if unpaid", "Rate 18% a year"],
    "consolidation": ["A longer term can mean more total interest even with a lower EMI", "Check prepayment charges on the old loans"],
}


def officer_view(r: dict) -> dict:
    p = r["profile"]
    for it in r["items"]:
        pts = []
        for s in it["signals"]:
            if s["contribution"] <= 0:
                continue
            v = s["value"]
            pct = f"{round(p['emi_share'] * 100)}%" if s["id"] in ("low_debt", "room_for_emi", "heavy_emi") else \
                f"{round(p['surplus_share'] * 100)}%"
            pts.append(dict(signal=s["id"], confirmed=s["confirmed"], text=TALK[s["id"]].format(v=v, pct=pct)))
        it["talking_points"] = pts[:3]
        it["disclose"] = DISCLOSE[it["id"]]
        it["do_not_pitch"] = "emi_guard" in it["failed_rules"]
    return r


# ------------------------------------------------------------------ consult requests (customer -> officer)
SCHEMA = """CREATE TABLE IF NOT EXISTS consults (id TEXT PRIMARY KEY, applicant_id TEXT, created REAL, status TEXT, body TEXT);"""


def _db():
    c = store.db()
    if getattr(store, "_consult_ready", None) is not c:
        c.executescript(SCHEMA)
        store._consult_ready = c
    return c


def _save(c: dict):
    import json
    with store._lock:
        _db().execute("INSERT OR REPLACE INTO consults VALUES (?,?,?,?,?)",
                      (c["id"], c["applicant_id"], c["created"], c["status"], json.dumps(c)))
        _db().commit()


def _list(aid: str | None = None) -> list[dict]:
    import json
    q, args = "SELECT body FROM consults", []
    if aid:
        q += " WHERE applicant_id=?"
        args.append(aid)
    with store._lock:
        rows = _db().execute(q + " ORDER BY created DESC", args).fetchall()
    return [json.loads(r[0]) for r in rows]


def _get(cid: str) -> dict:
    for c in _list():
        if c["id"] == cid:
            return c
    raise HTTPException(404, "Unknown request")


class ConsultReq(BaseModel):
    program_id: str
    note: str = Field(default="", max_length=300)


class ConsultResolve(BaseModel):
    outcome: str  # enrolled | not_interested | follow_up
    note: str = Field(default="", max_length=500)


@router.get("/api/programs/mine")
def mine(request: Request):
    from app.server import get_applicant
    p = S.customer(request)
    v = customer_view(recommend(get_applicant(p["user_id"])))
    v["consults"] = [dict(id=c["id"], program_id=c["program_id"], status=c["status"], outcome=c.get("outcome"))
                     for c in _list(p["user_id"])]
    return v


@router.get("/api/programs/{aid}")
def for_officer(aid: str, request: Request):
    from app.server import get_applicant
    from app.views import display_name
    p = S.staff(request)
    S.log_access(p, "view_programs", aid)
    a = get_applicant(aid)
    r = officer_view(recommend(a))
    r["name"] = display_name(a)
    r["applicant_id"] = aid
    return r


@router.post("/api/programs/consult")
def consult(req: ConsultReq, request: Request):
    p = S.customer(request)
    if req.program_id not in BY_ID:
        raise HTTPException(404, "Unknown program")
    open_ = [c for c in _list(p["user_id"]) if c["program_id"] == req.program_id and c["status"] == "open"]
    if open_:
        return open_[0]
    with store._lock:
        n = _db().execute("SELECT COUNT(*) FROM consults").fetchone()[0]
    now = time.time()
    c = dict(id=f"C-{n + 1:04d}", applicant_id=p["user_id"], program_id=req.program_id, created=now,
             status="open", note=req.note, history=[dict(ts=now, by="customer", status="open")])
    _save(c)
    store.emit("consult", dict(id=c["id"], applicant_id=p["user_id"], program_id=req.program_id))
    return c


@router.get("/api/consults")
def consults(request: Request):
    S.staff(request)
    return _list()


@router.post("/api/consults/{cid}/resolve")
def resolve(cid: str, req: ConsultResolve, request: Request):
    p = S.staff(request, ("officer",))
    if req.outcome not in ("enrolled", "not_interested", "follow_up"):
        raise HTTPException(400, "outcome must be enrolled, not_interested or follow_up")
    c = _get(cid)
    now = time.time()
    c.update(status="open" if req.outcome == "follow_up" else "closed", outcome=req.outcome)
    c["history"].append(dict(ts=now, by=p["user_id"], outcome=req.outcome, note=req.note))
    _save(c)
    S.log_access(p, f"consult_{req.outcome}", cid)
    store.emit("consult", dict(id=cid, applicant_id=c["applicant_id"], status=c["status"]))
    return c
