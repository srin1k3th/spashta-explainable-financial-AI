"""Record real responses from the seeded app for the frontend-only demo.

Run from the repository root:  python -m deploy.record_frontend

Starts the app on a copy of deploy/seed.sqlite, signs in as each role, and saves what the screens
would receive into frontend/recorded.json. Every number the frontend-only demo shows comes from here.
"""
import json
import shutil
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

from api.lan import SEED, create_app
from deploy.seed import CODE, ORIGIN, login, ok, wait

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend" / "recorded.json"
ROLES = ("monitor", "applicant", "banker")


def record():
    work = Path(tempfile.mkdtemp())
    path = work / "record.sqlite"
    shutil.copyfile(SEED, path)
    app = create_app(path, {"shared_demo": CODE})
    clients = {role: TestClient(app, headers=ORIGIN) for role in ROLES}
    monitor, applicant, banker = (clients[r] for r in ROLES)
    out = {"recorded_at": time.strftime("%Y-%m-%d %H:%M"), "get": {}, "cases": {}, "templates": {}}
    get = out["get"]

    def keep(client, path):
        get[path] = ok(client.get("/lan/" + path))
        return get[path]

    with monitor:
        for client in (applicant, banker):
            client.portal = monitor.portal
        for role, client in clients.items():
            login(client, role)

        states = {role: ok(clients[role].get(f"/lan/{role}/state")) for role in ROLES}
        out["training"] = states["monitor"]["training"]
        out["payments"] = {role: states[role]["payments"] for role in ("applicant", "banker", "monitor")}
        out["consults"] = {role: states[role].get("consults", []) for role in ("applicant", "banker")}
        out["display_name"] = states["applicant"].get("display_name", "")

        by_fixture = {}
        for case in states["banker"]["cases"]:
            fixture = (case.get("online") or {}).get("fixture", "meena")
            by_fixture[fixture] = case["id"]
            out["cases"][case["id"]] = {
                "fixture": fixture,
                **{role: next(c for c in states[role]["cases"] if c["id"] == case["id"]) for role in ROLES},
            }

        for role in ROLES:
            keep(clients[role], f"{role}/session")
        for fixture in ("meena", "arjun", "farida"):
            keep(applicant, f"applicant/form?fixture={fixture}")
        keep(banker, "banker/form")
        keep(applicant, "applicant/programs")
        keep(banker, "banker/records")
        keep(banker, "banker/report?refresh=0")
        get["banker/report?refresh=1"] = get["banker/report?refresh=0"]
        keep(monitor, "auditor/overview")

        for case_id, case in out["cases"].items():
            for part in ("details", "compare", "programs", "risk", "record"):
                keep(banker, f"banker/{case_id}/{part}")
            keep(monitor, f"auditor/{case_id}/risk")
            for revision in range(1, case["banker"]["revision"] + 1):
                get[f"banker/{case_id}/replay?revision={revision}"] = ok(
                    banker.post(f"/lan/banker/{case_id}/replay?revision={revision}"))

        for band in ("low", "watch", "high"):
            for offset in (0, 10, 20):
                page = keep(banker, f"banker/risk-book?band={band}&offset={offset}")
                for item in page["items"]:
                    keep(banker, f"banker/risk-book/{item['id']}?version={page['version']}")
                if offset + 10 >= page["total"]:
                    break

        # Responses to actions, recorded once.
        post = out["post"] = {}
        for fixture, case_id in by_fixture.items():
            form = get[f"applicant/form?fixture={fixture}"]["example"]
            post[f"offers:{fixture}"] = ok(applicant.post("/lan/applicant/offers", json={
                "fixture": fixture, "amount": form["loan_amount"], "months": form["loan_tenure_months"],
                "monthly_income": form["monthly_income"], "work_tenure_months": form["work_tenure_months"],
                "purpose": "other"}))
            post[f"check:{fixture}"] = ok(applicant.post(f"/lan/applicant/{case_id}/check", json={
                "amount": form["loan_amount"], "months": max(36, form["loan_tenure_months"])}))
        post["tamper-demo"] = ok(monitor.post("/lan/auditor/tamper-demo"))
        from api.loan.offers import PRODUCTS
        out["products"] = {name: list(terms) for name, terms in PRODUCTS.items()}

        # What-if checks: the live model's pass/fail over a grid of amounts, tenures and income proof,
        # for each profile (and Meena with her record corrected). One character per point: "1" = passed.
        import numpy as np
        from api.credit import application_row
        predict, cutoff = app.state.demo.active[0], app.state.demo.active[1]
        amounts = list(range(25000, 1000001, 25000))
        grid = out["check_grid"] = {"amounts": amounts, "months": [6, 60], "proof": [0, 3], "bases": {}}
        for fixture, case_id in by_fixture.items():
            case = out["cases"][case_id]["banker"]
            variants = {fixture: dict(case["inputs"])}
            for finding in case["result"].get("findings", []):
                variants[f"{fixture}|{finding['field']}"] = {**case["inputs"], finding["field"]: finding["correction"]}
            for key, inputs in variants.items():
                rows = [application_row({**inputs, "loan_amount": a, "loan_tenure_months": m, "income_proof": q})
                        for a in amounts for m in range(6, 61) for q in range(4)]
                passed = np.asarray(predict(np.asarray(rows))) < cutoff
                grid["bases"][key] = "".join("1" if x else "0" for x in passed)
        meena_pdf = applicant.get(f"/lan/applicant/{by_fixture['meena']}/packet.pdf")
        meena_pdf.raise_for_status()
        (OUT.parent / "packet.pdf").write_bytes(meena_pdf.content)

        # Templates for new applications: each profile, scored, before any decision.
        for fixture, case_id in by_fixture.items():
            out["templates"][fixture] = case_id

        # Meena after the bank accepts her record correction: a real rescore on revision 2.
        meena = by_fixture["meena"]
        ok(banker.post(f"/lan/banker/{meena}/review", json={
            "revision": 1, "outcome": "accepted", "apply_correction": True,
            "note": "Statement debit matches the due date; correcting the overdue days."}))
        wait(lambda: any(c["id"] == meena and c["revision"] == 2 and c["status"] == "scored"
                         for c in ok(banker.get("/lan/banker/state"))["cases"]), "the corrected rescore")
        states = {role: ok(clients[role].get(f"/lan/{role}/state")) for role in ROLES}
        corrected = {role: next(c for c in states[role]["cases"] if c["id"] == meena) for role in ROLES}
        out["corrected"] = {"source": meena, **corrected}
        for part in ("details", "compare", "programs", "risk", "record"):
            get[f"corrected/{part}"] = ok(banker.get(f"/lan/banker/{meena}/{part}"))
        get["corrected/auditor-risk"] = ok(monitor.get(f"/lan/auditor/{meena}/risk"))
        get["corrected/replay?revision=2"] = ok(banker.post(f"/lan/banker/{meena}/replay?revision=2"))

    shutil.rmtree(work, ignore_errors=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size // 1024} KB, {len(get)} recorded responses)")


if __name__ == "__main__":
    record()
