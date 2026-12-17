"""P3. Generate one offline, labelled synthetic Loans dataset with seed 42.

See SOURCES.md for survey inputs and simulation assumptions.
"""
from contextlib import closing
from datetime import date, timedelta
import json
from math import log, sqrt
import random
import sqlite3
import time

import numpy as np
import pandas as pd
from scipy.special import expit, ndtr

from loans.core.features import to_model_row
from loans.core.schema import load_schema
from .api import DB, SIZES

SEED = 42
N = sum(SIZES.values())
AS_OF = date.fromisoformat(load_schema().as_of)


def month(ago):
    year, m = divmod(AS_OF.year * 12 + AS_OF.month - 1 - ago, 12)
    return f"{year}-{m+1:02}"


MONTHS = [month(k) for k in range(6, 0, -1)]


def risk(row, thin, z, noise):
    """Blueprint §3 true logit before the population intercept."""
    dpd = row["max_dpd_12m"]
    declared = row["income_proof"] == "self_declared"
    return (1.2*z + (dpd >= 3) + .5*(dpd == 2) + .35*row["emi_bounces_6m"]
            + 1.8*max(row["card_utilisation_pct"]/100 - .5, 0)
            + 2*max(row["foir_after_loan"] - .5, 0) + .08*row["enquiries_6m"]
            - .4*log(row["monthly_income"]/30000) - .5*row["income_regularity"]
            + .3*declared + .4*(thin and declared) + noise)


def sample(rng, eligible, size):
    return rng.choice(np.flatnonzero(eligible), size, replace=False)


def plan(rng):
    """Stratify rare events before streaming the individual histories."""
    thin = rng.permutation(np.arange(N) < .15*N)
    z = rng.normal(size=N)
    # A shared latent shock affects prior delinquency and future default.
    quantile = ndtr(.35*z + sqrt(1-.35**2)*rng.normal(size=N))
    dpd = np.searchsorted([.78, .90, .95, .985], quantile)
    no_bounce = np.zeros(N, bool)
    no_bounce[sample(rng, dpd >= 3, round(.30*sum(dpd >= 3)))] = True
    error = np.full(N, "", dtype=object)
    count = min(round(.004*N), int(sum(dpd == 3))//5)
    stale = sample(rng, dpd == 0, count)
    error[stale] = "stale_dpd"
    matched = np.zeros(N, bool)
    matched[stale[:round(.70*count)]] = True
    for code in ("closed_but_open", "wrong_outstanding"):
        error[sample(rng, (error == "") & (dpd == 0), round(.01*N))] = code
    return zip(thin.tolist(), z.tolist(), dpd.tolist(), no_bounce.tolist(),
               error.tolist(), matched.tolist())


def profile(r):
    region = r.choice(load_schema().levels("region_cluster"))
    tier = r.randint(1, 3)
    gender = "F" if r.random() < .45 + .02*(2-tier) + .01*(int(region[1])-3) else "M"
    home = .30 if gender == "F" else .06
    occ = r.choices(["salaried", "gig", "home_based", "shop_based", "msme_owner"],
                    [.49, .11, home, (.4-home)*.7, (.4-home)*.3])[0]
    salaried = occ == "salaried"
    mean = 24434 if salaried else 20413
    income = round(r.lognormvariate(log(mean)-.55**2/2, .55))
    income = min(300000, max(8000, income))
    proof = r.choices(["salary_slip", "itr", "bank_statement", "self_declared"],
                      [75, 5, 15, 5] if salaried else [0, 30, 45, 25])[0]
    age = round(r.triangular(21, 65, 32))
    tenure = r.randint(1, min(480, (age-18)*12))
    return gender, dict(region_cluster=region, city_tier=tier, occupation=occ,
                        monthly_income=income, income_proof=proof,
                        age=age, work_tenure_months=tenure)


def history(r, app, thin, dpd, no_bounce, error, matched):
    income = app["monthly_income"]
    vintage = r.randint(7, 11) if thin else r.randint(12, min(240, (app["age"]-18)*12))
    bounces = 0
    if dpd >= 3 and not no_bounce:
        bounces = r.randint(1, 3)
    elif 0 < dpd < 3:
        bounces = int(r.random() < .45)
    lines, debits, closures, balances = [], [], [], []
    closed = error == "closed_but_open" or (not no_bounce and r.random() < .3)
    elsewhere = no_bounce or (error == "stale_dpd" and not matched)
    n_loans = 1 if thin else r.choices([1, 2, 3, 4], [55, 30, 12, 3])[0]
    for j in range(n_loans):
        tid = f"TL-{j+1}"
        paid = j == 0 and closed
        late = dpd if j == 0 else 0
        emi = round(income * r.uniform(.06, .24))
        opened = vintage if j == 0 else r.randint(7, vintage)
        kind = r.choice(["personal_loan", "gold_loan", "consumer_durable", "two_wheeler"])
        lines.append(dict(tradeline_id=tid, kind=kind, opened=month(opened),
                          closed=month(1) if paid else None, status="closed" if paid else "open",
                          sanctioned=emi*18, outstanding=0 if paid else emi*r.randint(2, 15),
                          emi=0 if paid else emi, credit_limit=None, dpd_bucket_12m=late,
                          late_month=MONTHS[1] if late else None))
        if paid:
            closures.append(dict(tradeline_id=tid, month=month(1), amount=emi))
        if j == 0 and elsewhere:
            continue
        for k, m in enumerate(MONTHS):
            debits.append(dict(tradeline_id=tid, month=m, amount=emi,
                               on_time=not (late and 1 <= k <= max(1, bounces))))
    if error == "wrong_outstanding" or r.random() < (.2 if thin else .65):
        limit = 2*income
        balance = round(limit*r.betavariate(2, 3))
        lines.append(dict(tradeline_id="CC", kind="credit_card", status="open",
                          opened=month(r.randint(1, vintage)), closed=None, sanctioned=limit,
                          credit_limit=limit, outstanding=balance, emi=0,
                          dpd_bucket_12m=0, late_month=None))
        balances.append(dict(tradeline_id="CC", month=month(1), closing_balance=balance))
    enquiries = [dict(date=(AS_OF-timedelta(days=d)).isoformat(), lender=r.choice(["Bank X", "NBFC A"]))
                 for d in r.sample(range(1, 183), min(12, int(r.expovariate(.45))))]
    bureau = dict(credit_vintage_months=vintage, tradelines=lines, enquiries=enquiries)
    regularity = round(r.betavariate(9 if app["occupation"] == "salaried" else 5, 2), 4)
    credits = [round(income*r.uniform(regularity, 2-regularity)) for _ in MONTHS]
    statement = dict(months_covered=MONTHS, emi_bounces_6m=bounces,
                     avg_monthly_balance=round(income*r.uniform(.1, 2)),
                     income_regularity=regularity, months_with_lender=r.randint(6, vintage),
                     monthly_credits=credits, emi_debits=debits,
                     loan_closures=closures, card_statements=balances)
    return bureau, statement


def plant(a, error):
    """Mutate only the observed bureau. Store one label for the primary changed field."""
    lines = a["bureau"]["tradelines"]
    t = lines[-1] if error == "wrong_outstanding" else lines[0]
    if error == "stale_dpd":
        field, value = "dpd_bucket_12m", 3
        t["late_month"] = MONTHS[1]
    elif error == "closed_but_open":
        field, value = "status", "open"
        emi = a["statement"]["loan_closures"][0]["amount"]
        t.update(closed=None, emi=emi, outstanding=emi*3)
    else:
        field, value = "outstanding", t["outstanding"] + round(.45*t["credit_limit"])
    true = t[field]
    t[field] = value
    return a["applicant_id"], error, t["tradeline_id"], field, true, value


def build(path=DB):
    """Write observed records, model rows and separate truth labels atomically."""
    start = time.perf_counter()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".building")
    r = random.Random(SEED)
    rng = np.random.default_rng(SEED)
    offsets = np.empty(N)
    rows = []
    splits = [s for s, size in SIZES.items() for _ in range(size)]
    with closing(sqlite3.connect(tmp)) as db:
        db.executescript("""
            DROP TABLE IF EXISTS applicants;
            DROP TABLE IF EXISTS labels;
            CREATE TABLE applicants(applicant_id TEXT PRIMARY KEY, record TEXT);
            CREATE TABLE labels(applicant_id TEXT PRIMARY KEY, error_type TEXT, tradeline_id TEXT,
                                field TEXT, true_value, observed_value);
        """)
        for i, (thin, z, dpd, no_bounce, error, match) in enumerate(plan(rng)):
            gender, app = profile(r)
            bureau, statement = history(r, app, thin, dpd, no_bounce, error, match)
            app.update(loan_amount=min(1000000, max(25000, round(
                app["monthly_income"] * r.uniform(1, 14) / 1000)*1000)),
                loan_tenure_months=r.choice([6, 12, 18, 24, 24, 36, 48, 60]))
            key = f"A{i+1:05d}"
            a = dict(applicant_id=key, synthetic_applicant=True, gender=gender,
                     as_of=AS_OF.isoformat(), application=app, bureau=bureau, statement=statement)
            row = to_model_row(a)
            offsets[i] = risk(row, thin, z, r.gauss(0, .2))
            if error:
                db.execute("INSERT INTO labels VALUES (?,?,?,?,?,?)", plant(a, error))
                row = to_model_row(a)
            db.execute("INSERT INTO applicants VALUES (?,?)", (key, json.dumps(a, separators=(",", ":"))))
            rows.append(dict(row, applicant_id=key, gender=gender, split=splits[i]))

        # Solve only the generator's intercept, before drawing any default outcomes.
        low, high = -30., 30.
        for _ in range(60):
            b0 = (low+high)/2
            if expit(offsets+b0).mean() < .08:
                low = b0
            else:
                high = b0
        frame = pd.DataFrame(rows)
        frame["default"] = (rng.random(N) < expit(offsets+b0)).astype(int)
        frame.to_sql("rows", db, if_exists="replace", index=False)
        db.commit()
    tmp.replace(path)
    print(f"Seed {SEED}, n={N}, intercept={b0:.6f}, default={frame.default.mean():.3%}, "
          f"elapsed={time.perf_counter()-start:.2f}s")


if __name__ == "__main__":
    build()
