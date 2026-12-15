import pytest

from app.models import Shg
from app.models.enums import Role, ScopeType
from seed.geography import seed_geography


@pytest.fixture
def geo(db):
    return seed_geography(db)


@pytest.fixture
def crp(make_user, geo):
    return make_user(Role.CRP, "9000009001",
                     [(ScopeType.GP, geo["gps"]["SUPA"].id), (ScopeType.GP, geo["gps"]["PAND"].id)])


def _create(client, auth, user, gp_id, **kw):
    body = {"gp_id": str(gp_id), "name": "चाचणी महिला बचत गट", "village": "सुपा",
            "total_savings": 5_000_000, "bank_account": "123456789012", **kw}
    return client.post("/api/v1/shgs", json=body, headers=auth(user))


def test_crp_creates_shg_in_own_gp(client, auth, crp, geo):
    r = _create(client, auth, crp, geo["gps"]["SUPA"].id)
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["bank_account_masked"] == "XXXXXXXX9012"
    assert "bank_account" not in b
    assert b["assigned_crp_id"] == str(crp.id) and b["member_count"] == 0


def test_bank_account_is_encrypted_at_rest(client, auth, crp, geo, db):
    shg_id = _create(client, auth, crp, geo["gps"]["SUPA"].id).json()["id"]
    from sqlalchemy import text
    raw = db.execute(text("SELECT bank_account FROM shg WHERE id=:i"), {"i": shg_id}).scalar()
    assert raw and "123456789012" not in raw


def test_crp_cannot_create_outside_area(client, auth, crp, geo):
    r = _create(client, auth, crp, geo["gps"]["GUNA"].id)
    assert r.status_code == 403 and r.json()["code"] == "GP_NOT_IN_AREA"


def test_gp_officer_cannot_create(client, auth, make_user, geo):
    officer = make_user(Role.GP_OFFICER, "9000009002", [(ScopeType.GP, geo["gps"]["SUPA"].id)])
    assert _create(client, auth, officer, geo["gps"]["SUPA"].id).status_code == 403


def test_list_scoping_and_search(client, auth, crp, geo, make_user, db):
    _create(client, auth, crp, geo["gps"]["SUPA"].id)
    db.add(Shg(gp_id=geo["gps"]["GUNA"].id, name="इतर गट", village="गुणवडी"))
    db.flush()
    assert client.get("/api/v1/shgs", headers=auth(crp)).json()["total"] == 1
    guna = make_user(Role.GP_OFFICER, "9000009003", [(ScopeType.GP, geo["gps"]["GUNA"].id)])
    r = client.get("/api/v1/shgs", params={"q": "इतर"}, headers=auth(guna)).json()
    assert r["total"] == 1 and r["items"][0]["name"] == "इतर गट"
    assert client.get("/api/v1/shgs", params={"q": "zzz"}, headers=auth(guna)).json()["total"] == 0


def test_bank_officer_cannot_list_shgs(client, auth, make_user):
    bo = make_user(Role.BANK_OFFICER, "9000009004")
    assert client.get("/api/v1/shgs", headers=auth(bo)).status_code == 403


def test_leader_sees_and_edits_only_own_shg(client, auth, crp, geo, make_user):
    shg_id = _create(client, auth, crp, geo["gps"]["SUPA"].id).json()["id"]
    leader = make_user(Role.SHG_LEADER, "9000009005", [(ScopeType.SHG, shg_id)])
    assert client.get("/api/v1/shgs", headers=auth(leader)).json()["total"] == 1
    r = client.patch(f"/api/v1/shgs/{shg_id}", json={"vo_name": "नवीन ग्रामसंघ"},
                     headers=auth(leader))
    assert r.status_code == 200 and r.json()["vo_name"] == "नवीन ग्रामसंघ"
    other = make_user(Role.SHG_LEADER, "9000009006")
    assert client.get(f"/api/v1/shgs/{shg_id}", headers=auth(other)).status_code == 404


def test_member_add_consent_update_delete(client, auth, crp, geo):
    shg_id = _create(client, auth, crp, geo["gps"]["SUPA"].id).json()["id"]
    r = client.post(f"/api/v1/shgs/{shg_id}/members", headers=auth(crp), json={
        "name": "सुनीता जाधव", "age": 35, "mobile": "9876543210", "skills": ["शिवणकाम"],
        "role_in_shg": "president", "consent": True})
    assert r.status_code == 201, r.text
    m = r.json()
    assert m["mobile_masked"] == "XXXXXX3210" and m["consent_at"] and m["consent_by"] == str(crp.id)
    r = client.patch(f"/api/v1/members/{m['id']}", json={"age": 36}, headers=auth(crp))
    assert r.json()["age"] == 36
    assert client.get(f"/api/v1/shgs/{shg_id}", headers=auth(crp)).json()["member_count"] == 1
    assert client.delete(f"/api/v1/members/{m['id']}", headers=auth(crp)).status_code == 204
    assert client.get(f"/api/v1/shgs/{shg_id}/members", headers=auth(crp)).json()["total"] == 0


def test_export_csv_and_json(client, auth, crp, geo):
    _create(client, auth, crp, geo["gps"]["SUPA"].id)
    r = client.get("/api/v1/shgs/export", params={"format": "csv"}, headers=auth(crp))
    assert r.status_code == 200 and "text/csv" in r.headers["content-type"]
    assert "चाचणी महिला बचत गट" in r.text
    r = client.get("/api/v1/shgs/export", params={"format": "json"}, headers=auth(crp))
    assert r.json()["total"] == 1
