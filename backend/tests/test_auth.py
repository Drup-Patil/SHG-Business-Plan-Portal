from app.models.enums import Role, ScopeType
from seed.geography import seed_geography

MOBILE = "9000009999"


def _login(client, mobile=MOBILE, otp="123456"):
    client.post("/api/v1/auth/otp/request", json={"mobile": mobile})
    return client.post("/api/v1/auth/otp/verify", json={"mobile": mobile, "otp": otp})


def test_demo_otp_login_returns_tokens(client, make_user):
    make_user(Role.SHG_LEADER, MOBILE)
    r = client.post("/api/v1/auth/otp/request", json={"mobile": MOBILE})
    assert r.status_code == 200 and r.json()["demo_otp"] == "123456"
    r = client.post("/api/v1/auth/otp/verify", json={"mobile": MOBILE, "otp": "123456"})
    assert r.status_code == 200
    body = r.json()
    assert body["access_token"] and body["refresh_token"]
    assert body["user"]["role"] == "shg_leader" and body["user"]["login_method"] == "otp"
    assert body["user"]["mobile_masked"] == "XXXXXX9999"


def test_unknown_mobile_is_rejected_bilingual(client):
    r = client.post("/api/v1/auth/otp/request", json={"mobile": "9000008888"})
    assert r.status_code == 404
    assert r.json()["code"] == "USER_NOT_FOUND" and r.json()["message_mr"]


def test_lock_after_five_wrong_otps(client, make_user):
    make_user(Role.SHG_LEADER, MOBILE)
    client.post("/api/v1/auth/otp/request", json={"mobile": MOBILE})
    codes = [client.post("/api/v1/auth/otp/verify", json={"mobile": MOBILE, "otp": "000000"})
             .json()["code"] for _ in range(5)]
    assert codes == ["OTP_WRONG"] * 4 + ["LOGIN_LOCKED"]
    r = client.post("/api/v1/auth/otp/verify", json={"mobile": MOBILE, "otp": "123456"})
    assert r.json()["code"] == "LOGIN_LOCKED"


def test_otp_rate_limit(client, make_user):
    make_user(Role.SHG_LEADER, MOBILE)
    for _ in range(5):
        assert client.post("/api/v1/auth/otp/request", json={"mobile": MOBILE}).status_code == 200
    r = client.post("/api/v1/auth/otp/request", json={"mobile": MOBILE})
    assert r.status_code == 429 and r.json()["code"] == "OTP_RATE_LIMIT"


def test_refresh_and_logout_revokes(client, make_user):
    make_user(Role.SHG_LEADER, MOBILE)
    tokens = _login(client).json()
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    h = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.post("/api/v1/auth/logout", headers=h).status_code == 200
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 401
    assert client.get("/api/v1/me", headers=h).status_code == 401


def test_me_requires_login(client):
    assert client.get("/api/v1/me").status_code == 401


def test_consent_and_language(client, make_user, auth):
    u = make_user(Role.SHG_LEADER, MOBILE)
    r = client.post("/api/v1/me/consent", json={"language": "en"}, headers=auth(u))
    assert r.status_code == 200
    assert r.json()["consent_at"] and r.json()["language"] == "en"


def test_gp_officer_sees_only_own_gp(client, db, make_user, auth):
    geo = seed_geography(db)
    supa = geo["gps"]["SUPA"]
    officer = make_user(Role.GP_OFFICER, MOBILE, [(ScopeType.GP, supa.id)])
    r = client.get("/api/v1/gps", headers=auth(officer))
    assert r.json()["total"] == 1 and r.json()["items"][0]["code"] == "SUPA"


def test_block_officer_sees_all_taluka_gps(client, db, make_user, auth):
    geo = seed_geography(db)
    bo = make_user(Role.BLOCK_OFFICER, MOBILE, [(ScopeType.TALUKA, geo["taluka"].id)])
    assert client.get("/api/v1/gps", headers=auth(bo)).json()["total"] == 10


def test_branches_forbidden_for_gp_officer(client, make_user, auth):
    officer = make_user(Role.GP_OFFICER, MOBILE)
    assert client.get("/api/v1/bank-branches", headers=auth(officer)).status_code == 403


PW = "Secret@123"


def _pw_login(client, password=PW, mobile=MOBILE):
    return client.post("/api/v1/auth/password/login", json={"mobile": mobile, "password": password})


def test_staff_cannot_use_otp(client, make_user):
    make_user(Role.CRP, MOBILE, password=PW)
    r = client.post("/api/v1/auth/otp/request", json={"mobile": MOBILE})
    assert r.status_code == 400 and r.json()["code"] == "USE_PASSWORD"


def test_staff_password_login(client, make_user):
    make_user(Role.CRP, MOBILE, password=PW)
    r = _pw_login(client)
    assert r.status_code == 200 and r.json()["user"]["login_method"] == "password"


def test_shg_woman_cannot_use_password(client, make_user):
    make_user(Role.SHG_MEMBER, MOBILE, password=PW)
    assert _pw_login(client).json()["code"] == "LOGIN_FAILED"


def test_password_lock_after_five_wrong(client, make_user):
    make_user(Role.BANK_OFFICER, MOBILE, password=PW)
    codes = [_pw_login(client, "wrong-pass").json()["code"] for _ in range(5)]
    assert codes == ["LOGIN_FAILED"] * 4 + ["LOGIN_LOCKED"]
    assert _pw_login(client).json()["code"] == "LOGIN_LOCKED"


def test_change_password(client, make_user):
    make_user(Role.GP_OFFICER, MOBILE, password=PW)
    h = {"Authorization": f"Bearer {_pw_login(client).json()['access_token']}"}
    r = client.post("/api/v1/me/password", headers=h,
                    json={"current_password": PW, "new_password": "NewPass@456"})
    assert r.status_code == 200
    assert _pw_login(client).status_code == 401
    assert _pw_login(client, "NewPass@456").status_code == 200


def test_admin_resets_password(client, make_user, auth):
    admin = make_user(Role.ADMIN, "9000009998", password=PW)
    crp = make_user(Role.CRP, MOBILE, password=PW)
    r = client.post(f"/api/v1/admin/users/{crp.id}/reset-password", headers=auth(admin),
                    json={"new_password": "Reset@7890"})
    assert r.status_code == 200
    assert _pw_login(client, "Reset@7890").status_code == 200


def test_demo_info_in_demo_mode(client):
    r = client.get("/api/v1/auth/demo-info")
    assert r.status_code == 200 and len(r.json()["accounts"]) == 7
