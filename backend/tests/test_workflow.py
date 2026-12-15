"""M10 review and bank workflow (FR-10.1-10.7)."""

import pytest

from app.models.enums import PlanStatus as S
from app.models.enums import Role, ScopeType
from app.services.settings import seed_settings
from app.services.workflow import BANK, BUILDER, CRP, allowed_actions, missing_fields
from seed.geography import seed_geography
from seed.templates import seed_templates


# ---------- pure rules ----------
def test_allowed_actions_by_role_and_status():
    assert allowed_actions(S.DRAFT, {BUILDER}) == ["submit"]
    assert allowed_actions(S.SUBMITTED, {BUILDER}) == []
    assert allowed_actions(S.SUBMITTED, {BUILDER, CRP}) == ["return", "approve"]
    assert allowed_actions(S.CRP_APPROVED, {BUILDER, CRP}) == ["send_to_bank"]
    assert allowed_actions(S.SENT_TO_BANK, {BANK}) == [
        "start_review",
        "raise_query",
        "sanction",
        "reject",
    ]
    assert allowed_actions(S.BANK_QUERY, {BUILDER}) == ["answer_query"]
    assert allowed_actions(S.SANCTIONED, {BANK}) == ["disburse"]
    assert allowed_actions(S.REJECTED, {BUILDER, CRP, BANK}) == []


def test_missing_fields():
    assert missing_fields("return", {"remark": "  "}) == ["remark"]
    assert missing_fields("sanction", {"amount": 0, "on_date": None}) == ["amount", "on_date"]
    assert missing_fields("approve", {}) == []


# ---------- endpoints ----------
@pytest.fixture
def wf(db, make_user, client, auth):
    seed_settings(db)
    geo = seed_geography(db)
    tpl = seed_templates(db)
    gp = geo["gps"]["SUPA"]
    branch = next(b for b in geo["branches"] if gp.id in b.gp_ids)
    other = next(b for b in geo["branches"] if b.id != branch.id)
    crp = make_user(Role.CRP, "9000008201", [(ScopeType.GP, gp.id)])
    shg = client.post(
        "/api/v1/shgs",
        headers=auth(crp),
        json={
            "gp_id": str(gp.id),
            "name": "कार्यप्रवाह गट",
            "village": "सुपा",
            "assigned_crp_id": str(crp.id),
        },
    ).json()
    leader = make_user(Role.SHG_LEADER, "9000008202", [(ScopeType.SHG, shg["id"])])
    bank = make_user(Role.BANK_OFFICER, "9000008203", [(ScopeType.BRANCH, branch.id)])
    bank2 = make_user(Role.BANK_OFFICER, "9000008204", [(ScopeType.BRANCH, other.id)])
    plan = client.post(
        "/api/v1/plans",
        headers=auth(leader),
        json={"shg_id": shg["id"], "template_id": str(tpl["papad"].id)},
    ).json()
    return dict(crp=crp, leader=leader, bank=bank, bank2=bank2, plan=plan, branch=branch)


def act(client, auth, user, pid, action, **kw):
    return client.post(
        f"/api/v1/plans/{pid}/status", headers=auth(user), json={"action": action, **kw}
    )


def test_full_path_to_disbursed(client, auth, wf):
    pid = wf["plan"]["id"]
    assert wf["plan"]["actions"] == ["submit"]
    r = act(client, auth, wf["leader"], pid, "submit")
    assert r.status_code == 200 and r.json()["status"] == "submitted" and not r.json()["editable"]
    assert (
        act(client, auth, wf["leader"], pid, "approve").status_code == 403
    )  # leader is not the CRP
    assert act(client, auth, wf["crp"], pid, "approve").json()["status"] == "crp_approved"
    r = act(client, auth, wf["crp"], pid, "send_to_bank", branch=str(wf["branch"].id))
    assert r.json()["status"] == "sent_to_bank" and r.json()["bank_branch_id"] == str(
        wf["branch"].id
    )
    # only the chosen branch sees it
    assert client.get(f"/api/v1/plans/{pid}", headers=auth(wf["bank2"])).status_code == 404
    assert act(client, auth, wf["bank"], pid, "start_review").json()["status"] == "bank_review"
    r = act(client, auth, wf["bank"], pid, "sanction", amount=6_000_000, on_date="2026-12-15")
    assert r.json()["status"] == "sanctioned" and r.json()["sanctioned_amount"] == 6_000_000
    r = act(client, auth, wf["bank"], pid, "disburse", amount=6_000_000, on_date="2026-12-20")
    assert r.json()["status"] == "disbursed" and r.json()["actions"] == []
    tl = client.get(f"/api/v1/plans/{pid}/timeline", headers=auth(wf["leader"])).json()
    assert [e["to_status"] for e in tl] == [
        "draft",
        "submitted",
        "crp_approved",
        "sent_to_bank",
        "bank_review",
        "sanctioned",
        "disbursed",
    ]
    assert tl[1]["actor_name"] and tl[5]["amount"] == 6_000_000


def test_return_needs_remark_and_edit_makes_new_version(client, auth, wf):
    pid = wf["plan"]["id"]
    act(client, auth, wf["leader"], pid, "submit")
    r = act(client, auth, wf["crp"], pid, "return")
    assert r.status_code == 422 and r.json()["code"] == "FIELDS_REQUIRED"
    r = act(client, auth, wf["crp"], pid, "return", remark="किंमत तपासा")
    assert r.json()["status"] == "returned" and r.json()["editable"]
    r = client.put(
        f"/api/v1/plans/{pid}/steps/market", headers=auth(wf["leader"]), json={"buyers": ["hotels"]}
    )
    assert r.json()["version_no"] == 2
    vs = client.get(f"/api/v1/plans/{pid}/versions", headers=auth(wf["crp"])).json()
    assert [(v["version_no"], v["locked"], v["current"]) for v in vs] == [
        (2, False, True),
        (1, True, False),
    ]
    v1 = client.get(f"/api/v1/plans/{pid}/versions/1", headers=auth(wf["crp"])).json()
    assert (
        not v1["editable"]
        and v1["current_version_no"] == 2
        and v1["data"]["market"]["buyers"] == []
    )
    tl = client.get(f"/api/v1/plans/{pid}/timeline", headers=auth(wf["leader"])).json()
    assert tl[-1]["remark"] == "किंमत तपासा"


def test_submitted_plan_is_locked(client, auth, wf):
    pid = wf["plan"]["id"]
    act(client, auth, wf["leader"], pid, "submit")
    r = client.put(
        f"/api/v1/plans/{pid}/steps/market", headers=auth(wf["leader"]), json={"buyers": []}
    )
    assert r.status_code == 409 and r.json()["code"] == "PLAN_LOCKED"
    assert act(client, auth, wf["leader"], pid, "submit").json()["code"] == "STATUS_CHANGED"


def test_cannot_submit_with_funding_gap(client, auth, wf):
    pid = wf["plan"]["id"]
    f = {
        **wf["plan"]["data"]["funding"],
        "own_contribution": wf["plan"]["data"]["funding"]["own_contribution"] + 100,
    }
    client.put(f"/api/v1/plans/{pid}/steps/funding", headers=auth(wf["leader"]), json=f)
    r = act(client, auth, wf["leader"], pid, "submit")
    assert r.status_code == 409 and r.json()["code"] == "FUNDING_GAP"


def test_bank_query_round_trip(client, auth, wf):
    pid = wf["plan"]["id"]
    act(client, auth, wf["leader"], pid, "submit")
    act(client, auth, wf["crp"], pid, "approve")
    act(client, auth, wf["crp"], pid, "send_to_bank", branch=str(wf["branch"].id))
    assert (
        act(client, auth, wf["bank"], pid, "raise_query", remark="Quotation?").json()["status"]
        == "bank_query"
    )
    r = client.put(
        f"/api/v1/plans/{pid}/steps/market", headers=auth(wf["leader"]), json={"buyers": ["hotels"]}
    )
    assert r.status_code == 200 and r.json()["version_no"] == 2
    r = act(client, auth, wf["leader"], pid, "answer_query", remark="जोडले")
    assert r.json()["status"] == "bank_review" and r.json()["locked"]
    r = act(client, auth, wf["bank"], pid, "reject", remark="Not viable")
    assert r.json()["status"] == "rejected"


def test_notifications(client, auth, wf):
    pid = wf["plan"]["id"]
    act(client, auth, wf["leader"], pid, "submit")
    n = client.get("/api/v1/notifications", headers=auth(wf["crp"])).json()
    assert n["total"] == 1 and "पाठवला" in n["items"][0]["title_mr"]
    assert (
        client.get("/api/v1/notifications", headers=auth(wf["leader"])).json()["total"] == 0
    )  # not the actor
    assert (
        client.get("/api/v1/notifications", headers=auth(wf["bank"])).json()["total"] == 0
    )  # not sent yet
    act(client, auth, wf["crp"], pid, "approve")
    act(client, auth, wf["crp"], pid, "send_to_bank", branch=str(wf["branch"].id))
    assert client.get("/api/v1/notifications/unread-count", headers=auth(wf["bank"])).json() == {
        "unread": 1
    }
    assert client.get("/api/v1/notifications/unread-count", headers=auth(wf["bank2"])).json() == {
        "unread": 0
    }
    nid = client.get("/api/v1/notifications", headers=auth(wf["leader"])).json()["items"][0]["id"]
    assert (
        client.post(f"/api/v1/notifications/{nid}/read", headers=auth(wf["leader"])).status_code
        == 204
    )
    assert (
        client.post(f"/api/v1/notifications/{nid}/read", headers=auth(wf["crp"])).status_code == 404
    )
    client.post("/api/v1/notifications/read-all", headers=auth(wf["leader"]))
    assert client.get("/api/v1/notifications/unread-count", headers=auth(wf["leader"])).json() == {
        "unread": 0
    }


def test_comments(client, auth, wf, make_user):
    pid = wf["plan"]["id"]
    r = client.post(
        f"/api/v1/plans/{pid}/comments",
        headers=auth(wf["crp"]),
        json={"step_key": "funding", "body": "स्वतःचा हिस्सा वाढवा"},
    )
    assert r.status_code == 201 and r.json()["version_no"] == 1
    assert (
        client.post(
            f"/api/v1/plans/{pid}/comments",
            headers=auth(wf["crp"]),
            json={"step_key": "nope", "body": "x"},
        ).status_code
        == 404
    )
    cs = client.get(f"/api/v1/plans/{pid}/comments", headers=auth(wf["leader"])).json()
    assert cs[0]["step_key"] == "funding" and cs[0]["author_role"] == "crp"
    assert client.get("/api/v1/notifications", headers=auth(wf["leader"])).json()["total"] == 1
    cid = cs[0]["id"]
    assert (
        client.post(
            f"/api/v1/plans/{pid}/comments/{cid}/resolve", headers=auth(wf["leader"])
        ).status_code
        == 204
    )
    assert client.get(f"/api/v1/plans/{pid}/comments", headers=auth(wf["leader"])).json()[0][
        "resolved"
    ]
    gp_off = make_user(Role.GP_OFFICER, "9000008205", [(ScopeType.GP, wf["branch"].gp_ids[0])])
    if client.get(f"/api/v1/plans/{pid}", headers=auth(gp_off)).status_code == 200:
        assert (
            client.post(
                f"/api/v1/plans/{pid}/comments", headers=auth(gp_off), json={"body": "x"}
            ).status_code
            == 403
        )


def test_timeline_export(client, auth, wf):
    r = client.get(
        f"/api/v1/plans/{wf['plan']['id']}/timeline/export?format=csv", headers=auth(wf["crp"])
    )
    assert r.status_code == 200 and "plan_no" in r.text
