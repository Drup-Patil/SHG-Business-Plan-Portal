"""Scheme matching endpoints, subsidy apply/remove, steps 7-9 and PDF download."""

import pytest

from app.models.enums import Role, ScopeType
from app.services.settings import seed_settings
from seed.geography import seed_geography
from seed.schemes import seed_schemes
from seed.templates import seed_templates


@pytest.fixture
def plan(db, make_user, client, auth):
    seed_settings(db)
    geo = seed_geography(db)
    tpl = seed_templates(db)
    seed_schemes(db)
    crp = make_user(Role.CRP, "9000008101", [(ScopeType.GP, geo["gps"]["SUPA"].id)])
    shg = client.post(
        "/api/v1/shgs",
        headers=auth(crp),
        json={
            "gp_id": str(geo["gps"]["SUPA"].id),
            "name": "योजना चाचणी गट",
            "village": "सुपा",
            "formation_date": "2020-01-01",
            "repayment_status": "regular",
        },
    ).json()
    p = client.post(
        "/api/v1/plans",
        headers=auth(crp),
        json={"shg_id": shg["id"], "template_id": str(tpl["papad"].id)},
    ).json()
    return {"crp": crp, "plan": p, "geo": geo}


def test_new_plan_prefills_steps_7_to_9(plan):
    d = plan["plan"]["data"]
    assert len(d["risks"]["items"]) == 2 and not d["risks"]["items"][0]["checked"]
    assert {x["status"] for x in d["licences"]["items"]} == {"needed"}
    assert d["market"]["tips"]


def test_save_market_step(client, auth, plan):
    body = {"buyers": ["weekly_market", "hotels"], "selling_plan": "आठवडी बाजारात स्टॉल"}
    r = client.put(
        f"/api/v1/plans/{plan['plan']['id']}/steps/market", headers=auth(plan["crp"]), json=body
    )
    assert r.status_code == 200 and r.json()["data"]["market"]["buyers"] == [
        "weekly_market",
        "hotels",
    ]
    bad = client.put(
        f"/api/v1/plans/{plan['plan']['id']}/steps/market",
        headers=auth(plan["crp"]),
        json={"buyers": ["moon"]},
    )
    assert bad.status_code == 422


def test_scheme_list_and_apply(client, auth, plan):
    pid = plan["plan"]["id"]
    rows = client.get(f"/api/v1/plans/{pid}/schemes", headers=auth(plan["crp"])).json()
    by = {r["code"]: r for r in rows}
    assert len(rows) == 6 and by["pmfme"]["result"] == "eligible" and by["pmfme"]["documents"]
    r = client.post(
        f"/api/v1/plans/{pid}/schemes/{by['pmfme']['scheme_id']}/apply", headers=auth(plan["crp"])
    )
    assert r.status_code == 200
    f, res = r.json()["data"]["funding"], r.json()["results"]
    assert f["subsidy"] == by["pmfme"]["subsidy_amount"] and res["funding_gap"] == 0
    rows = client.get(f"/api/v1/plans/{pid}/schemes", headers=auth(plan["crp"])).json()
    assert rows[0]["code"] == "pmfme" and rows[0]["applied"]
    r = client.delete(f"/api/v1/plans/{pid}/schemes/apply", headers=auth(plan["crp"]))
    assert r.json()["data"]["funding"]["subsidy"] == 0 and r.json()["results"]["funding_gap"] == 0


def test_cannot_apply_ineligible_scheme(client, auth, plan):
    pid = plan["plan"]["id"]
    details = {**plan["plan"]["data"]["details"], "unit_status": "existing"}
    client.put(f"/api/v1/plans/{pid}/steps/details", headers=auth(plan["crp"]), json=details)
    by = {
        r["code"]: r
        for r in client.get(f"/api/v1/plans/{pid}/schemes", headers=auth(plan["crp"])).json()
    }
    assert by["pmegp"]["result"] == "not_eligible"
    r = client.post(
        f"/api/v1/plans/{pid}/schemes/{by['pmegp']['scheme_id']}/apply", headers=auth(plan["crp"])
    )
    assert r.status_code == 409 and r.json()["code"] == "SCHEME_NOT_ELIGIBLE"


def test_gp_officer_can_view_but_not_apply(client, auth, plan, make_user):
    gp = make_user(Role.GP_OFFICER, "9000008102", [(ScopeType.GP, plan["geo"]["gps"]["SUPA"].id)])
    pid = plan["plan"]["id"]
    rows = client.get(f"/api/v1/plans/{pid}/schemes", headers=auth(gp)).json()
    assert (
        client.post(
            f"/api/v1/plans/{pid}/schemes/{rows[0]['scheme_id']}/apply", headers=auth(gp)
        ).status_code
        == 403
    )


@pytest.mark.parametrize("lang,kind", [("mr", "full"), ("en", "full"), ("mr", "summary")])
def test_pdf_download(client, auth, plan, lang, kind):
    r = client.get(
        f"/api/v1/plans/{plan['plan']['id']}/pdf?lang={lang}&kind={kind}", headers=auth(plan["crp"])
    )
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content[:5] == b"%PDF-" and plan["plan"]["plan_no"] in r.headers["content-disposition"]


def test_pdf_hidden_outside_scope(client, auth, plan, make_user):
    other = make_user(
        Role.GP_OFFICER, "9000008103", [(ScopeType.GP, plan["geo"]["gps"]["GUNA"].id)]
    )
    assert (
        client.get(f"/api/v1/plans/{plan['plan']['id']}/pdf", headers=auth(other)).status_code
        == 404
    )
