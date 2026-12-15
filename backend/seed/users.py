"""Demo users with made-up names and demo mobile numbers (900000xxxx).

Staff log in with password DEMO_PASSWORD; SHG women log in with OTP 123456 (demo mode).

SHG leaders are seeded with the SHGs (seed/shgs.py).
"""

import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.crypto import hash_mobile
from app.core.passwords import hash_password
from app.models import User, UserScope
from app.models.enums import Role, ScopeType

DEMO_PASSWORD = os.getenv("SEED_DEMO_PASSWORD", "Demo@1234")
_PW_HASH: str | None = None


def _demo_hash() -> str:
    global _PW_HASH
    _PW_HASH = _PW_HASH or hash_password(DEMO_PASSWORD)
    return _PW_HASH


CRP_NAMES = ["सुनीता जाधव", "मंगल पवार", "रेखा शिंदे", "अनिता काळे", "वैशाली गायकवाड"]
BANK_NAMES = ["राजेश कुलकर्णी", "संदीप देशमुख", "अमोल भोसले", "प्रशांत माने", "विकास घोरपडे"]


def _user(db: Session, mobile: str, name: str, role: Role,
          scopes: list[tuple[ScopeType, object]]) -> User:
    user = db.scalar(select(User).where(User.mobile_hash == hash_mobile(mobile)))
    if user:
        if not user.uses_otp and not user.password_hash:
            user.password_hash = _demo_hash()
        return user
    user = User(mobile=mobile, mobile_hash=hash_mobile(mobile), name=name, role=role,
                password_hash=None if role in (Role.SHG_LEADER, Role.SHG_MEMBER) else _demo_hash())
    db.add(user)
    db.flush()
    for st, sid in scopes:
        db.add(UserScope(user_id=user.id, scope_type=st, scope_id=sid))
    return user


def seed_users(db: Session, geo: dict) -> dict[str, User]:
    """Returns {gp_code: crp} for assigning SHGs."""
    gps = list(geo["gps"].values())
    _user(db, "9000000001", "प्रशासक (नमुना)", Role.ADMIN, [])
    _user(db, "9000000002", "तालुका अधिकारी (नमुना)", Role.BLOCK_OFFICER,
          [(ScopeType.TALUKA, geo["taluka"].id)])
    for i, gp in enumerate(gps, start=1):
        _user(db, f"90000001{i:02d}", f"ग्रामसेवक {gp.name_mr}", Role.GP_OFFICER,
              [(ScopeType.GP, gp.id)])
    crp_by_gp: dict[str, User] = {}
    for i, name in enumerate(CRP_NAMES, start=1):  # each CRP covers 2 GPs (FR-3.3)
        pair = gps[(i - 1) * 2: i * 2]
        crp = _user(db, f"90000002{i:02d}", name, Role.CRP, [(ScopeType.GP, g.id) for g in pair])
        crp_by_gp.update({g.code: crp for g in pair})
    for i, (name, br) in enumerate(zip(BANK_NAMES, geo["branches"], strict=True), start=1):
        _user(db, f"90000003{i:02d}", name, Role.BANK_OFFICER, [(ScopeType.BRANCH, br.id)])
    return crp_by_gp
