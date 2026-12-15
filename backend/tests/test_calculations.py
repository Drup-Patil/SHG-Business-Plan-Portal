"""Calculation engine tests. The worked example below is checked by hand (rupees):

Business: 1 machine Rs 50,000 (machinery) + shed Rs 20,000 (setup) -> capital Rs 70,000.
Raw material 1 kg @ Rs 40 + packaging Rs 10 -> variable cost Rs 50 / unit.
Fixed costs Rs 5,000 / month. 20 units/day x 25 days; utilisation 60/70/80%; no seasonality.
  Units/month: Y1 = 20x25x0.6 = 300, Y2 = 350, Y3 = 400
  Y1 running cost = 300x50 + 5,000 = Rs 20,000 ; working capital (1 month) = Rs 20,000
  Total project cost = 70,000 + 20,000 = Rs 90,000
  Cost per unit = 20,000 / 300 = Rs 66.67 ; suggested price (20% margin) = 66.67 x 1.2 = Rs 80.00
  Depreciation = (50,000 x 10% + 20,000 x 5%) / 12 = 6,000 / 12 = Rs 500 / month
  Price Rs 100: monthly profit Y1 = 30,000 - 20,000 - 500 = Rs 9,500
                                Y2 = 35,000 - 22,500 - 500 = Rs 12,000
                                Y3 = 40,000 - 25,000 - 500 = Rs 14,500
  Average = (9,500 + 12,000 + 14,500) / 3 = Rs 12,000 ; payback = 90,000 / 12,000 = 7.5 months
  Break-even = 5,000 / (100 - 50) = 100 units / month
With a bank loan of Rs 60,000 at 12% for 12 months:
  r = 1%, (1.01)^12 = 1.126825 ; EMI = 600 x 1.126825 / 0.126825 = Rs 5,330.93
  Month 1: interest = Rs 600.00, principal = Rs 4,730.93 ; net profit = 9,500 - 600 = Rs 8,900
  DSCR month 1 = (8,900 + 500 + 600) / 5,330.93 = 1.876
"""

import copy

from app.services.calculations import (
    assess_viability,
    calculate,
    emi,
    line_total,
    repayment_schedule,
    total_capital_cost,
)
from app.services.settings import DEFAULTS

CFG = DEFAULTS["calc"]
V = DEFAULTS["viability"]
NO_LOAN = {"amount": 0, "annual_rate": 0.12, "tenure_months": 12}

BASE = {
    "details": {"title": "Test", "start_month": "2027-01", "members": []},
    "capital": {
        "items": [
            {
                "name_mr": "यंत्र",
                "name_en": "Machine",
                "kind": "machinery",
                "qty": 1,
                "rate": 50_000_00,
            },
            {"name_mr": "शेड", "name_en": "Shed", "kind": "setup", "qty": 1, "rate": 20_000_00},
        ]
    },
    "running": {
        "raw_materials": [
            {
                "name_mr": "माल",
                "name_en": "Material",
                "unit_mr": "किलो",
                "unit_en": "kg",
                "qty_per_unit": 1,
                "rate": 40_00,
            }
        ],
        "packaging_per_unit": 10_00,
        "fixed_costs": [
            {"key": "other", "name_mr": "इतर", "name_en": "Other", "monthly": 5_000_00}
        ],
    },
    "production": {
        "unit_mr": "नग",
        "unit_en": "unit",
        "units_per_day": 20,
        "working_days": 25,
        "capacity_utilisation": [0.6, 0.7, 0.8],
        "seasonal_factors": [1.0] * 12,
        "market_price": 100_00,
        "target_margin": 0.2,
        "selling_price": 100_00,
        "working_capital_months": 1,
    },
    "funding": {
        "own_contribution": 90_000_00,
        "subsidy": 0,
        "shg_loan": NO_LOAN,
        "bank_loan": NO_LOAN,
    },
}


def plan(**changes):
    d = copy.deepcopy(BASE)
    for path, value in changes.items():
        node = d
        *keys, last = path.split("__")
        for k in keys:
            node = node[k]
        node[last] = value
    return d


def test_line_total_rounds_half_up():
    assert line_total(0.8, 12000) == 9600
    assert line_total(0.005, 100) == 1
    assert line_total(3, 1_200_000) == 3_600_000


def test_total_capital_cost_papad():
    items = [{"qty": 1, "rate": r * 100} for r in (25000, 3000, 3000, 8000, 5000, 10000)]
    assert total_capital_cost(items) == 54_000_00


def test_worked_example_without_loan():
    r = calculate(BASE, CFG)
    assert r["total_capital_cost"] == 70_000_00
    assert r["units_per_month_y1"] == 300
    assert r["variable_cost_per_unit"] == 50_00
    assert r["monthly_running_cost_y1"] == 20_000_00
    assert r["working_capital"] == 20_000_00
    assert r["total_project_cost"] == 90_000_00
    assert r["cost_per_unit"] == 66_67
    assert r["suggested_price"] == 80_00
    assert r["monthly_depreciation"] == 500_00
    assert [r["months"][i]["net_profit"] for i in (0, 12, 24)] == [9_500_00, 12_000_00, 14_500_00]
    assert r["avg_monthly_net_profit"] == 12_000_00
    assert r["payback_months"] == 7.5
    assert r["breakeven_units_per_month"] == 100
    assert r["avg_dscr"] is None
    assert r["funding_gap"] == 0
    assert [y["net_profit"] for y in r["years"]] == [114_000_00, 144_000_00, 174_000_00]


def test_emi_and_schedule_worked_example():
    assert emi(60_000_00, 0.12, 12) == 5_330_93
    s = repayment_schedule(60_000_00, 0.12, 12)
    assert s[0] == {
        "month": 1,
        "opening": 60_000_00,
        "interest": 600_00,
        "principal": 4_730_93,
        "emi": 5_330_93,
        "closing": 55_269_07,
    }
    assert sum(x["principal"] for x in s) == 60_000_00
    assert s[-1]["closing"] == 0
    assert emi(12_000_00, 0, 12) == 1_000_00


def test_loan_month_one_and_dscr():
    r = calculate(
        plan(funding__bank_loan={"amount": 60_000_00, "annual_rate": 0.12, "tenure_months": 12}),
        CFG,
    )
    m1 = r["months"][0]
    assert (m1["interest"], m1["principal"], m1["net_profit"]) == (600_00, 4_730_93, 8_900_00)
    assert r["emi_bank"] == 5_330_93
    assert r["avg_dscr"] > 1.5


def test_seasonality_and_members():
    seasonal = [0.5] + [1.0] * 11
    r = calculate(
        plan(
            production__seasonal_factors=seasonal,
            details__members=[
                {"shg_member_id": "00000000-0000-0000-0000-000000000001", "monthly_wage": 1_000_00},
                {"shg_member_id": "00000000-0000-0000-0000-000000000002", "monthly_wage": 0},
            ],
        ),
        CFG,
    )
    assert r["months"][0]["units"] == 150 and r["months"][1]["units"] == 300
    assert r["fixed_monthly_costs"] == 6_000_00  # wages added to fixed costs
    share = r["profit_share_per_member"]
    assert r["income_per_member"][0]["monthly"] == share + 1_000_00


def test_viability_green():
    v = assess_viability(calculate(BASE, CFG), V)
    assert v["level"] == "green" and v["reasons"] == [] and v["suggestions"] == []


def test_viability_red_price_below_cost_with_suggestion():
    v = assess_viability(calculate(plan(production__selling_price=60_00), CFG), V)
    assert v["level"] == "red"
    codes = {x["code"] for x in v["reasons"]}
    assert {"price_below_cost", "loss_after_month"} <= codes
    raise_price = next(s for s in v["suggestions"] if s["code"] == "raise_price")
    assert raise_price["params"]["min_price"] == 66_67
    assert len(v["suggestions"]) <= 3


def test_viability_yellow_price_above_market():
    v = assess_viability(calculate(plan(production__selling_price=120_00), CFG), V)
    assert v["level"] == "yellow"
    assert [x["code"] for x in v["reasons"]] == ["price_above_market"]
    assert v["reasons"][0]["params"]["pct"] == 20.0


def test_viability_red_low_dscr():
    big = {"amount": 85_000_00, "annual_rate": 0.12, "tenure_months": 6}
    v = assess_viability(calculate(plan(funding__bank_loan=big), CFG), V)
    assert "dscr_low" in {x["code"] for x in v["reasons"]} and v["level"] == "red"
