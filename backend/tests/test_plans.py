import pytest

from app.models.enums import Role, ScopeType
from app.services.settings import seed_settings
from seed.geography import seed_geography
from seed.templates import seed_templates


@pytest.fixture
def setup(db, make_user, client, auth):
    seed_settings(db)
    geo = seed_geography(db)
    tpl = seed_templates(db)
    crp = make_user(Role.CRP, "9000008001", [(ScopeType.GP, geo["gps"]["SUPA"].id)])
    shg = client.post(
        "/api/v1/shgs",
        headers=auth(crp),
        json={"gp_id": str(geo["gps"]["SUPA"].id), "name": "चाचणी गट", "village": "सुपा"},
    ).json()
    member = client.post(
        f"/api/v1/shgs/{shg['id']}/members",
        headers=auth(crp),
        json={"name": "सदस्य एक", "consent": True},
    ).json()
    return {"crp": crp, "shg": shg, "member": member, "papad": tpl["papad"], "geo": geo}


def _create(client, auth, s, **kw):
    return client.post(
        "/api/v1/plans",
        headers=auth(s["crp"]),
        json={"shg_id": s["shg"]["id"], "template_id": str(s["papad"].id), **kw},
    )


def test_create_from_template_prefills_and_calculates(client, auth, setup):
    r = _create(client, auth, setup)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["plan_no"].startswith("BRM-SUPA-") and p["status"] == "draft" and p["editable"]
    assert len(p["data"]["capital"]["items"]) == 6
    assert p["results"]["total_capital_cost"] == 54_000_00
    assert p["viability"] in ("green", "yellow", "red")
    f = p["data"]["funding"]
    assert f["own_contribution"] + f["bank_loan"]["amount"] == p["results"]["total_project_cost"]


def test_save_step_recalculates(client, auth, setup):
    p = _create(client, auth, setup).json()
    prod = {**p["data"]["production"], "selling_price": 1_00}  # Rs 1: far below cost
    r = client.put(
        f"/api/v1/plans/{p['id']}/steps/production", headers=auth(setup["crp"]), json=prod
    )
    assert r.status_code == 200, r.text
    assert r.json()["viability"] == "red"
    codes = [x["code"] for x in r.json()["viability_detail"]["reasons"]]
    assert "price_below_cost" in codes
    assert r.json()["viability_detail"]["reasons"][0]["message_mr"]


def test_negative_values_rejected(client, auth, setup):
    p = _create(client, auth, setup).json()
    bad = {**p["data"]["production"], "units_per_day": -5}
    r = client.put(
        f"/api/v1/plans/{p['id']}/steps/production", headers=auth(setup["crp"]), json=bad
    )
    assert r.status_code == 422


def test_details_members_must_be_in_shg(client, auth, setup):
    p = _create(client, auth, setup).json()
    d = {
        **p["data"]["details"],
        "members": [{"shg_member_id": setup["member"]["id"], "monthly_wage": 0}],
    }
    assert (
        client.put(
            f"/api/v1/plans/{p['id']}/steps/details", headers=auth(setup["crp"]), json=d
        ).status_code
        == 200
    )
    d["members"] = [{"shg_member_id": "00000000-0000-0000-0000-000000000009"}]
    r = client.put(f"/api/v1/plans/{p['id']}/steps/details", headers=auth(setup["crp"]), json=d)
    assert r.json()["code"] == "MEMBER_NOT_IN_SHG"


def test_preview_does_not_save(client, auth, setup):
    p = _create(client, auth, setup).json()
    data = {**p["data"], "production": {**p["data"]["production"], "selling_price": 500_00}}
    r = client.post(
        f"/api/v1/plans/{p['id']}/calculate", headers=auth(setup["crp"]), json={"data": data}
    )
    assert r.status_code == 200 and r.json()["results"]["selling_price"] == 500_00
    again = client.get(f"/api/v1/plans/{p['id']}", headers=auth(setup["crp"])).json()
    assert again["data"]["production"]["selling_price"] != 500_00


def test_copy_plan(client, auth, setup):
    p = _create(client, auth, setup).json()
    r = client.post(
        "/api/v1/plans",
        headers=auth(setup["crp"]),
        json={"shg_id": setup["shg"]["id"], "copy_from_plan_id": p["id"], "title": "प्रत"},
    )
    assert (
        r.status_code == 201 and r.json()["title"] == "प्रत" and r.json()["plan_no"] != p["plan_no"]
    )


def test_scoping_and_roles(client, auth, setup, make_user):
    p = _create(client, auth, setup).json()
    other_gp = make_user(
        Role.GP_OFFICER, "9000008002", [(ScopeType.GP, setup["geo"]["gps"]["GUNA"].id)]
    )
    assert client.get(f"/api/v1/plans/{p['id']}", headers=auth(other_gp)).status_code == 404
    supa = make_user(
        Role.GP_OFFICER, "9000008003", [(ScopeType.GP, setup["geo"]["gps"]["SUPA"].id)]
    )
    r = client.get(f"/api/v1/plans/{p['id']}", headers=auth(supa))
    assert r.status_code == 200 and r.json()["editable"] is False
    r = client.put(
        f"/api/v1/plans/{p['id']}/steps/details", headers=auth(supa), json=p["data"]["details"]
    )
    assert r.status_code == 403
    assert client.get("/api/v1/plans", headers=auth(supa)).json()["total"] == 1
