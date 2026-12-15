"""Scheme matching rules (pure functions). Money in paise; L = one lakh rupees."""

from app.services.scheme_text import with_text
from app.services.schemes import apply_subsidy, match_scheme, subsidy_amount
from seed.schemes import SCHEMES

L = 100 * 100_000
BY_CODE = {s["code"]: s for s in SCHEMES}


def ctx(**kw):
    base = dict(
        category="food_processing",
        project_cost=1 * L,
        capital_cost=60_000_00,
        bank_loan=80_000_00,
        shg_loan=0,
        own_contribution=10_000_00,
        applicant_type="shg",
        unit_status="new",
        shg_age_months=24,
        repayment_status="regular",
    )
    return {**base, **kw}


def codes(m):
    return [r["code"] for r in m["reasons"]]


def test_pmegp_subsidy_35_percent_of_project_cost():
    # Worked example: project ₹1,00,000 -> 35% = ₹35,000
    m = match_scheme(BY_CODE["pmegp"], ctx())
    assert m["result"] == "eligible" and m["subsidy_amount"] == 35_000_00


def test_pmegp_existing_unit_and_service_cap():
    m = match_scheme(BY_CODE["pmegp"], ctx(unit_status="existing"))
    assert m["result"] == "not_eligible" and "new_unit_only" in codes(m)
    m = match_scheme(BY_CODE["pmegp"], ctx(category="services", project_cost=25 * L))
    assert codes(m) == ["cost_above_max"] and m["reasons"][0]["params"]["max"] == 20 * L
    m = match_scheme(
        BY_CODE["pmegp"], ctx(category="manufacturing", project_cost=25 * L, own_contribution=2 * L)
    )
    assert m["result"] == "eligible"


def test_pmegp_livestock_is_maybe():
    m = match_scheme(BY_CODE["pmegp"], ctx(category="livestock"))
    assert m["result"] == "maybe" and codes(m) == ["category_check"]


def test_pmfme_only_food_and_capped_on_capital_cost():
    # 35% of capital ₹60,000 = ₹21,000
    assert match_scheme(BY_CODE["pmfme"], ctx())["subsidy_amount"] == 21_000_00
    big = ctx(project_cost=50 * L, capital_cost=40 * L, own_contribution=5 * L)
    assert subsidy_amount(BY_CODE["pmfme"], big) == 10 * L  # capped at ₹10 lakh
    m = match_scheme(BY_CODE["pmfme"], ctx(category="textiles"))
    assert m["result"] == "not_eligible" and codes(m) == ["category_not_allowed"]


def test_own_share_rule():
    m = match_scheme(BY_CODE["pmfme"], ctx(own_contribution=9_999_00))  # needs 10% = ₹10,000
    assert codes(m) == ["own_share_low"] and m["reasons"][0]["params"]["amount"] == 10_000_00


def test_mudra_tiers_and_limit():
    notes = lambda m: [n for n in m["notes"] if n["code"] == "tier"]  # noqa: E731
    assert (
        notes(match_scheme(BY_CODE["mudra"], ctx(bank_loan=50_000_00)))[0]["params"]["tier"]
        == "shishu"
    )
    assert (
        notes(match_scheme(BY_CODE["mudra"], ctx(bank_loan=50_001_00)))[0]["params"]["tier"]
        == "kishore"
    )
    assert (
        notes(match_scheme(BY_CODE["mudra"], ctx(bank_loan=8 * L)))[0]["params"]["tier"] == "tarun"
    )
    m = match_scheme(BY_CODE["mudra"], ctx(bank_loan=21 * L))
    assert codes(m) == ["loan_above_max"]


def test_umed_rf_grant_and_shg_age():
    m = match_scheme(BY_CODE["umed_rf"], ctx())
    assert m["result"] == "eligible" and m["subsidy_amount"] == 15_000_00
    assert codes(match_scheme(BY_CODE["umed_rf"], ctx(shg_age_months=2))) == ["shg_too_young"]
    assert match_scheme(BY_CODE["umed_rf"], ctx(shg_age_months=None))["result"] == "maybe"
    assert codes(match_scheme(BY_CODE["umed_rf"], ctx(applicant_type="individual_woman"))) == [
        "applicant_not_allowed"
    ]


def test_bank_linkage_repayment():
    assert (
        match_scheme(BY_CODE["bank_linkage"], ctx(repayment_status="irregular"))["result"]
        == "maybe"
    )
    m = match_scheme(BY_CODE["bank_linkage"], ctx(repayment_status="overdue"))
    assert m["result"] == "not_eligible" and codes(m) == ["repayment_bad"]
    assert (
        match_scheme(BY_CODE["bank_linkage"], ctx(repayment_status="none"))["result"] == "eligible"
    )


def test_not_eligible_gets_no_subsidy():
    m = match_scheme(BY_CODE["pmegp"], ctx(unit_status="existing"))
    assert m["subsidy_amount"] == 0 and not [n for n in m["notes"] if n["code"] == "subsidy"]


def test_apply_subsidy_reduces_bank_loan():
    f = {
        "own_contribution": 10_000_00,
        "subsidy": 0,
        "shg_loan": {"amount": 5_000_00, "annual_rate": 0.12, "tenure_months": 24},
        "bank_loan": {"amount": 85_000_00, "annual_rate": 0.11, "tenure_months": 36},
    }
    out = apply_subsidy(f, 1 * L, 35_000_00)
    assert out["subsidy"] == 35_000_00 and out["bank_loan"]["amount"] == 50_000_00
    assert f["bank_loan"]["amount"] == 85_000_00  # input not changed
    assert apply_subsidy(f, 1 * L, 2 * L)["bank_loan"]["amount"] == 0


def test_reason_text_is_bilingual():
    m = match_scheme(BY_CODE["pmegp"], ctx(category="services", project_cost=25 * L))
    r = with_text(m["reasons"])[0]
    assert "₹20,00,000" in r["message_en"] and "₹20,00,000" in r["message_mr"]
