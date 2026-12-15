import copy

from app.models.enums import Role
from seed.templates import TEMPLATES, seed_templates


def test_seed_has_ten_valid_templates(db):
    assert len(seed_templates(db)) == 10


def test_list_filter_and_card_investment(client, auth, make_user, db):
    seed_templates(db)
    u = make_user(Role.CRP, "9000009101")
    r = client.get("/api/v1/templates", headers=auth(u)).json()
    assert r["total"] == 10
    r = client.get("/api/v1/templates", params={"category": "livestock"}, headers=auth(u)).json()
    assert {t["code"] for t in r["items"]} == {"dairy_2cows", "goat_10_1"}
    papad = next(t for t in client.get("/api/v1/templates", params={"size": 50},
                                       headers=auth(u)).json()["items"] if t["code"] == "papad")
    assert papad["typical_investment"] == 54_000_00  # hand-checked in test_calculations


def test_detail_has_defaults(client, auth, make_user, db):
    t = seed_templates(db)["tiffin"]
    u = make_user(Role.SHG_LEADER, "9000009102")
    d = client.get(f"/api/v1/templates/{t.id}", headers=auth(u)).json()
    assert d["defaults"]["market_price"] == 8000 and len(d["risks"]) == 2


def test_admin_crud_and_validation(client, auth, make_user):
    admin = make_user(Role.ADMIN, "9000009103")
    body = copy.deepcopy(TEMPLATES[0]) | {"code": "papad_custom"}
    r = client.post("/api/v1/admin/templates", json=body, headers=auth(admin))
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r = client.patch(f"/api/v1/admin/templates/{tid}", json={"is_active": False},
                     headers=auth(admin))
    assert r.json()["version"] == 2 and r.json()["is_active"] is False
    bad = copy.deepcopy(body) | {"code": "bad_one"}
    bad["defaults"]["working_days"] = 40
    r = client.post("/api/v1/admin/templates", json=bad, headers=auth(admin))
    assert r.status_code == 422 and r.json()["message_mr"]
    assert client.delete(f"/api/v1/admin/templates/{tid}", headers=auth(admin)).status_code == 204


def test_non_admin_cannot_edit(client, auth, make_user):
    crp = make_user(Role.CRP, "9000009104")
    assert client.get("/api/v1/admin/templates", headers=auth(crp)).status_code == 403
