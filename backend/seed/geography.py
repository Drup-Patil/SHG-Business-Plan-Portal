"""Pune district, Baramati taluka, the 10 GPs and 5 sample bank branches (FR-3.1, FR-3.2)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BankBranch, District, GramPanchayat, Taluka

# (code, English, Marathi). LGD codes left empty until confirmed.
GPS = [
    ("SUPA", "Supa", "सुपा"),
    ("PAND", "Pandare", "पांढरे"),
    ("MURM", "Murum", "मुरूम"),
    ("WANE", "Wanewadi", "वाणेवाडी"),
    ("MORG", "Morgaon", "मोरगाव"),
    ("KATE", "Katewadi", "काटेवाडी"),
    ("PIMP", "Pimpali", "पिंपळी"),
    ("KARA", "Karanje", "करंजे"),
    ("DORL", "Dorlewadi", "डोर्लेवाडी"),
    ("GUNA", "Gunawadi", "गुणवडी"),
]

# Dummy branch names until real branches are confirmed (BRD seed data). Each serves 2 GPs.
BRANCHES = [
    ("Sample Gramin Bank", "Supa", "SMPL0000001", ["SUPA", "PAND"]),
    ("Sample Gramin Bank", "Morgaon", "SMPL0000002", ["MURM", "MORG"]),
    ("Sample Co-op Bank", "Wanewadi", "SMPC0000003", ["WANE", "KATE"]),
    ("Sample Co-op Bank", "Pimpali", "SMPC0000004", ["PIMP", "KARA"]),
    ("Sample District Bank", "Dorlewadi", "SMPD0000005", ["DORL", "GUNA"]),
]


def seed_geography(db: Session) -> dict:
    district = db.scalar(select(District).where(District.code == "PUNE"))
    if not district:
        district = District(code="PUNE", name_en="Pune", name_mr="पुणे")
        db.add(district)
        db.flush()
    taluka = db.scalar(select(Taluka).where(Taluka.name_en == "Baramati"))
    if not taluka:
        taluka = Taluka(district_id=district.id, name_en="Baramati", name_mr="बारामती")
        db.add(taluka)
        db.flush()
    gps: dict[str, GramPanchayat] = {}
    for code, en, mr in GPS:
        gp = db.scalar(select(GramPanchayat).where(GramPanchayat.code == code))
        if not gp:
            gp = GramPanchayat(taluka_id=taluka.id, code=code, name_en=en, name_mr=mr)
            db.add(gp)
            db.flush()
        gps[code] = gp
    branches: list[BankBranch] = []
    for bank, name, ifsc, gp_codes in BRANCHES:
        br = db.scalar(select(BankBranch).where(BankBranch.ifsc == ifsc))
        if not br:
            br = BankBranch(bank_name=bank, branch_name=name, ifsc=ifsc,
                            gp_ids=[gps[c].id for c in gp_codes])
            db.add(br)
            db.flush()
        branches.append(br)
    return {"district": district, "taluka": taluka, "gps": gps, "branches": branches}
