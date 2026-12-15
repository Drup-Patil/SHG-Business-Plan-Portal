"""40 sample SHGs (4 per GP) with 10-12 members each, and 20 SHG leader logins.
All names are made up; leader mobiles 90000004NN, member mobiles 90000005NN (OTP login);
bank accounts are random digits."""

import random
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.crypto import hash_mobile, mask_account
from app.models import Shg, ShgMember, User, UserScope
from app.models.enums import Role, ScopeType

SHG_WORDS = ["जिजाऊ", "सावित्रीबाई", "अहिल्या", "रमाई", "लक्ष्मी", "दुर्गा", "यशोदा", "क्रांती",
             "प्रगती", "उन्नती", "समृद्धी", "जागृती", "सखी", "स्वयंसिद्धा", "तेजस्विनी", "भरारी",
             "आधार", "संगम", "साईकृपा", "गजलक्ष्मी"]
FIRST = ["सुनीता", "मनीषा", "कविता", "संगीता", "अर्चना", "वंदना", "शोभा", "आशा", "रंजना",
         "सविता", "मीना", "उषा", "छाया", "ज्योती", "पूजा", "स्वाती", "प्रियांका", "शीतल",
         "रुपाली", "सुवर्णा", "लता", "नंदा", "माधुरी", "अलका"]
LAST = ["जाधव", "पवार", "शिंदे", "काळे", "गायकवाड", "भोसले", "माने", "कदम", "चव्हाण", "मोरे",
        "देशमुख", "खोमणे", "तावरे", "जगताप", "निंबाळकर", "बनकर", "गावडे", "लोणकर"]
EDUCATION = ["४ थी", "७ वी", "१० वी", "१२ वी", "पदवी", "शिक्षण नाही"]
SKILLS = ["स्वयंपाक", "शिवणकाम", "पशुपालन", "शेती", "हिशोब", "विक्री", "भरतकाम", "पापड-लोणचे"]
REPAYMENT = ["regular", "regular", "regular", "irregular", "none"]


def seed_shgs(db: Session, geo: dict, crp_by_gp: dict) -> list[Shg]:
    rng = random.Random(2026)  # deterministic sample data
    shgs: list[Shg] = []
    leader_no = 0
    for gi, (code, gp) in enumerate(geo["gps"].items()):
        for k in range(4):
            name = f"{SHG_WORDS[(gi * 2 + k) % 20]} महिला बचत गट" + (" - २" if k >= 2 else "")
            shg = db.scalar(select(Shg).where(Shg.gp_id == gp.id, Shg.name == name))
            if shg:
                if k < 2:
                    leader_no += 1
                    _ensure_member_login(db, shg, leader_no)
                shgs.append(shg)
                continue
            account = "".join(str(rng.randint(0, 9)) for _ in range(12))
            shg = Shg(
                gp_id=gp.id, name=name, village=gp.name_mr,
                formation_date=date(rng.randint(2014, 2023), rng.randint(1, 12), 1),
                vo_name=f"{gp.name_mr} ग्रामसंघ", clf_name="बारामती प्रभाग संघ",
                bank_account=account, bank_account_masked=mask_account(account),
                total_savings=rng.randrange(20_000, 150_000, 500) * 100,
                existing_loan_outstanding=rng.choice([0, 0, 50_000, 100_000, 150_000]) * 100,
                repayment_status=rng.choice(REPAYMENT),
                assigned_crp_id=crp_by_gp[code].id,
            )
            db.add(shg)
            db.flush()
            crp = crp_by_gp[code]
            for m in range(rng.randint(10, 12)):
                role = ["president", "secretary", "treasurer"][m] if m < 3 else "member"
                member = ShgMember(
                    shg_id=shg.id, name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                    age=rng.randint(22, 55), education=rng.choice(EDUCATION),
                    skills=rng.sample(SKILLS, 2), role_in_shg=role,
                    consent_at=datetime(2026, 11, rng.randint(1, 28), tzinfo=UTC),
                    consent_by=crp.id, created_by=crp.id,
                )
                if m == 0 and k < 2:  # first two SHGs per GP: president gets a leader login
                    leader_no += 1
                    mobile = f"90000004{leader_no:02d}"
                    user = User(mobile=mobile, mobile_hash=hash_mobile(mobile),
                                name=member.name, role=Role.SHG_LEADER)
                    db.add(user)
                    db.flush()
                    db.add(UserScope(user_id=user.id, scope_type=ScopeType.SHG, scope_id=shg.id))
                    member.user_id, member.mobile = user.id, mobile
                db.add(member)
            if k < 2:
                db.flush()
                _ensure_member_login(db, shg, leader_no)
            shgs.append(shg)
    db.flush()
    return shgs


def _ensure_member_login(db: Session, shg: Shg, n: int) -> None:
    """Gives the SHG's secretary an OTP login (role shg_member), mobile 90000005NN."""
    mobile = f"90000005{n:02d}"
    if db.scalar(select(User).where(User.mobile_hash == hash_mobile(mobile))):
        return
    member = db.scalar(select(ShgMember).where(ShgMember.shg_id == shg.id,
                                               ShgMember.role_in_shg == "secretary"))
    if not member or member.user_id:
        return
    user = User(mobile=mobile, mobile_hash=hash_mobile(mobile), name=member.name,
                role=Role.SHG_MEMBER)
    db.add(user)
    db.flush()
    db.add(UserScope(user_id=user.id, scope_type=ScopeType.SHG, scope_id=shg.id))
    member.user_id, member.mobile = user.id, mobile
