"""Six schemes (FR-8.1). Limits and rates are SAMPLE values taken from the public guidelines
as understood at build time — the team must check them against the latest official
guidelines before the demo (BRD: 'checked by the team before the demo'). Money is paise."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import Scheme

L = 100 * 100_000  # one lakh rupees in paise
R = 100  # one rupee in paise
ALL_APPLICANTS = ["shg", "individual_woman", "group"]


def doc(mr: str, en: str) -> dict:
    return {"name_mr": mr, "name_en": en}


AADHAAR = doc("आधार कार्ड", "Aadhaar card")
PHOTO = doc("पासपोर्ट फोटो", "Passport photo")
REPORT = doc("व्यवसाय आराखडा (प्रकल्प अहवाल)", "Business plan (project report)")
PASSBOOK = doc("बँक पासबुक", "Bank passbook")
RESOLUTION = doc("बचत गटाचा ठराव", "SHG resolution")
SHG_BOOKS = doc("बचत गटाची हिशोब पुस्तके / ग्रेडिंग", "SHG books of account / grading")
QUOTES = doc("यंत्रे व साहित्याची कोटेशन", "Quotations for machines and items")

SCHEMES = [
    dict(code="pmegp", name_mr="पंतप्रधान रोजगार निर्मिती कार्यक्रम (PMEGP)",
         name_en="Prime Minister's Employment Generation Programme (PMEGP)",
         description_mr="नवीन उद्योगासाठी बँक कर्जावर अनुदान. ग्रामीण भागातील महिलांसाठी प्रकल्प खर्चाच्या ३५% अनुदान. मंजुरीनंतर EDP प्रशिक्षण आवश्यक.",
         description_en="Subsidy on a bank loan for a new enterprise. 35% of project cost for women in rural areas. EDP training needed after sanction.",
         official_url="https://www.kviconline.gov.in/pmegpeportal/",
         subsidy_pct=35, subsidy_cap=None, own_contribution_pct=5,
         rules={"categories": ["food_processing", "manufacturing", "textiles", "services", "agri_allied"],
                "categories_maybe": ["livestock"],
                "max_project_cost": 50 * L, "max_project_cost_by_category": {"services": 20 * L},
                "applicant_types": ALL_APPLICANTS, "new_unit_only": True, "subsidy_base": "project_cost"},
         documents=[AADHAAR, PHOTO, REPORT, PASSBOOK, QUOTES,
                    doc("ग्रामीण भागाचा दाखला", "Rural area certificate"),
                    doc("EDP प्रशिक्षण प्रमाणपत्र (मंजुरीनंतर)", "EDP training certificate (after sanction)")]),
    dict(code="pmfme", name_mr="पंतप्रधान सूक्ष्म अन्न प्रक्रिया उद्योग योजना (PMFME)",
         name_en="PM Formalisation of Micro Food Processing Enterprises (PMFME)",
         description_mr="अन्न प्रक्रिया उद्योगासाठी पात्र प्रकल्प खर्चाच्या ३५% (कमाल ₹१० लाख) अनुदान. बचत गट सदस्यांना खेळत्या भांडवलासाठी बीज भांडवलही मिळू शकते.",
         description_en="35% credit-linked subsidy on eligible project cost (max ₹10 lakh) for food processing. SHG members may also get seed capital.",
         official_url="https://pmfme.mofpi.gov.in/",
         subsidy_pct=35, subsidy_cap=10 * L, own_contribution_pct=10,
         rules={"categories": ["food_processing"], "applicant_types": ALL_APPLICANTS,
                "subsidy_base": "capital_cost"},
         documents=[AADHAAR, PHOTO, REPORT, PASSBOOK, QUOTES,
                    doc("FSSAI नोंदणी", "FSSAI registration"), doc("उद्यम नोंदणी", "Udyam registration")]),
    dict(code="mudra", name_mr="प्रधानमंत्री मुद्रा योजना (शिशु / किशोर / तरुण)",
         name_en="Pradhan Mantri Mudra Yojana (Shishu / Kishore / Tarun)",
         description_mr="तारणाशिवाय व्यवसाय कर्ज. शिशु ₹५०,००० पर्यंत, किशोर ₹५ लाख पर्यंत, तरुण ₹१० लाख पर्यंत, तरुण प्लस ₹२० लाख पर्यंत. अनुदान नाही.",
         description_en="Collateral-free business loans: Shishu up to ₹50,000, Kishore up to ₹5 lakh, Tarun up to ₹10 lakh, Tarun Plus up to ₹20 lakh. No subsidy.",
         official_url="https://www.mudra.org.in/",
         subsidy_pct=0, subsidy_cap=None, own_contribution_pct=0,
         rules={"max_bank_loan": 20 * L, "applicant_types": ALL_APPLICANTS,
                "tiers": [{"code": "shishu", "max_loan": 50_000 * R}, {"code": "kishore", "max_loan": 5 * L},
                          {"code": "tarun", "max_loan": 10 * L}, {"code": "tarun_plus", "max_loan": 20 * L}]},
         documents=[AADHAAR, PHOTO, REPORT, PASSBOOK, QUOTES, doc("पत्त्याचा पुरावा", "Address proof")]),
    dict(code="umed_rf", name_mr="उमेद फिरता निधी (Revolving Fund)",
         name_en="UMED Revolving Fund (DAY-NRLM)",
         description_mr="किमान ३ महिने जुन्या व पंचसूत्री पाळणाऱ्या बचत गटाला ₹१५,००० फिरता निधी (परत न करायचा).",
         description_en="₹15,000 revolving fund grant for SHGs at least 3 months old that follow the Panchasutra.",
         official_url="https://umed.in/",
         subsidy_pct=0, subsidy_cap=None, own_contribution_pct=0,
         rules={"applicant_types": ["shg"], "min_shg_age_months": 3, "grant_amount": 15_000 * R},
         documents=[RESOLUTION, SHG_BOOKS, PASSBOOK]),
    dict(code="umed_cif", name_mr="उमेद समुदाय गुंतवणूक निधी (CIF)",
         name_en="UMED Community Investment Fund (CIF)",
         description_mr="ग्रामसंघामार्फत बचत गटाला उत्पन्नवाढीसाठी कमी व्याजाचे कर्ज. नियमित परतफेड आवश्यक.",
         description_en="Low-interest loan to the SHG through the Village Organisation for livelihoods. Regular repayment needed.",
         official_url="https://umed.in/",
         subsidy_pct=0, subsidy_cap=None, own_contribution_pct=0,
         rules={"applicant_types": ["shg"], "min_shg_age_months": 6,
                "repayment_ok": ["regular", "none"], "repayment_maybe": ["irregular"],
                "max_shg_loan": 1_50_000 * R},
         documents=[RESOLUTION, SHG_BOOKS, doc("ग्रामसंघाची शिफारस", "Village Organisation recommendation")]),
    dict(code="bank_linkage", name_mr="बँक जोडणी कर्ज (DAY-NRLM)",
         name_en="SHG bank linkage loan (DAY-NRLM)",
         description_mr="बचत गटाला ₹२० लाखांपर्यंत तारणाशिवाय बँक कर्ज; वेळेवर परतफेडीवर व्याज सवलत.",
         description_en="Collateral-free bank loan to the SHG up to ₹20 lakh, with interest subvention for prompt repayment.",
         official_url="https://aajeevika.gov.in/",
         subsidy_pct=0, subsidy_cap=None, own_contribution_pct=0,
         rules={"applicant_types": ["shg"], "min_shg_age_months": 6,
                "repayment_ok": ["regular", "none"], "repayment_maybe": ["irregular"],
                "max_bank_loan": 20 * L},
         documents=[RESOLUTION, SHG_BOOKS, PASSBOOK, REPORT, doc("सदस्यांचे आधार / KYC", "Members' Aadhaar / KYC")]),
]


def seed_schemes(db: Session) -> dict[str, Scheme]:
    out: dict[str, Scheme] = {}
    for data in SCHEMES:
        s = db.scalar(select(Scheme).where(Scheme.code == data["code"]))
        if not s:
            s = Scheme(**data)
            db.add(s)
            db.flush()
        out[s.code] = s
    return out
