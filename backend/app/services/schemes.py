"""Scheme matching (FR-8.2) — pure functions, no database access.

A scheme's eligibility rules are data (scheme.rules JSONB, seeded from the official
guidelines and checked by the team before the demo). Matching returns:
  eligible      every rule passes
  maybe         no rule fails, but some information is missing (e.g. business type unknown)
  not_eligible  at least one rule fails; each failing rule becomes a named reason

Supported rule keys (all optional):
  categories            list of allowed business categories
  categories_maybe      categories that need a case-by-case check -> "maybe"
  min_project_cost      paise
  max_project_cost      paise (default limit)
  max_project_cost_by_category  {category: paise}
  applicant_types       allowed: shg / individual_woman / group
  new_unit_only         bool
  min_shg_age_months    int (needs the SHG formation date)
  repayment_ok          allowed SHG repayment statuses
  repayment_maybe       statuses that give "maybe" (e.g. irregular)
  max_bank_loan         paise
  max_shg_loan          paise
  subsidy_base          "project_cost" (default) or "capital_cost"
  grant_amount          fixed grant in paise (e.g. UMED revolving fund)
  tiers                 [{code, max_loan}] — loan tier note (e.g. Mudra Shishu/Kishore/Tarun)
Scheme columns used: subsidy_pct (percent), subsidy_cap (paise), own_contribution_pct (percent).
"""

from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal

ELIGIBLE, MAYBE, NOT_ELIGIBLE = "eligible", "maybe", "not_eligible"


def _r(x) -> int:
    return int(Decimal(str(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def subsidy_amount(scheme: Mapping, ctx: Mapping) -> int:
    """Subsidy or grant the plan would get from this scheme (paise)."""
    rules = scheme.get("rules") or {}
    pct = Decimal(str(scheme.get("subsidy_pct") or 0)) / 100
    base = (
        ctx["capital_cost"] if rules.get("subsidy_base") == "capital_cost" else ctx["project_cost"]
    )
    amount = _r(base * pct) if pct else 0
    cap = scheme.get("subsidy_cap")
    if cap is not None and amount > cap:
        amount = cap
    return amount + int(rules.get("grant_amount") or 0)


def match_scheme(scheme: Mapping, ctx: Mapping) -> dict:
    """ctx keys: category (str|None), project_cost, capital_cost, bank_loan, shg_loan,
    own_contribution (paise), applicant_type, unit_status, shg_age_months (int|None),
    repayment_status (str|None)."""
    rules = scheme.get("rules") or {}
    fails: list[dict] = []
    missing: list[dict] = []
    notes: list[dict] = []
    cat = ctx.get("category")
    cost = ctx["project_cost"]

    if rules.get("categories") or rules.get("categories_maybe"):
        allowed = rules.get("categories") or []
        if cat is None:
            missing.append({"code": "category_unknown", "params": {}})
        elif cat in (rules.get("categories_maybe") or []):
            missing.append({"code": "category_check", "params": {"category": cat}})
        elif cat not in allowed:
            fails.append({"code": "category_not_allowed", "params": {"category": cat}})

    if rules.get("min_project_cost") is not None and cost < rules["min_project_cost"]:
        fails.append({"code": "cost_below_min", "params": {"min": rules["min_project_cost"]}})
    max_cost = (rules.get("max_project_cost_by_category") or {}).get(
        cat or "", rules.get("max_project_cost")
    )
    if max_cost is not None and cost > max_cost:
        fails.append({"code": "cost_above_max", "params": {"max": max_cost}})

    if rules.get("applicant_types") and ctx.get("applicant_type") not in rules["applicant_types"]:
        fails.append(
            {"code": "applicant_not_allowed", "params": {"types": rules["applicant_types"]}}
        )

    if rules.get("new_unit_only") and ctx.get("unit_status") == "existing":
        fails.append({"code": "new_unit_only", "params": {}})

    if rules.get("min_shg_age_months") is not None:
        age = ctx.get("shg_age_months")
        if age is None:
            missing.append({"code": "shg_age_unknown", "params": {}})
        elif age < rules["min_shg_age_months"]:
            fails.append(
                {"code": "shg_too_young", "params": {"months": rules["min_shg_age_months"]}}
            )

    if rules.get("repayment_ok"):
        st = ctx.get("repayment_status")
        if st in (rules.get("repayment_maybe") or []):
            missing.append({"code": "repayment_check", "params": {}})
        elif st not in rules["repayment_ok"]:
            fails.append({"code": "repayment_bad", "params": {}})

    if rules.get("max_bank_loan") is not None and ctx["bank_loan"] > rules["max_bank_loan"]:
        fails.append({"code": "loan_above_max", "params": {"max": rules["max_bank_loan"]}})
    if rules.get("max_shg_loan") is not None and ctx["shg_loan"] > rules["max_shg_loan"]:
        fails.append({"code": "shg_loan_above_max", "params": {"max": rules["max_shg_loan"]}})

    own_pct = scheme.get("own_contribution_pct") or 0
    if own_pct and cost > 0:
        need = _r(Decimal(cost) * Decimal(str(own_pct)) / 100)
        if ctx["own_contribution"] < need:
            fails.append(
                {"code": "own_share_low", "params": {"pct": float(own_pct), "amount": need}}
            )

    for tier in rules.get("tiers") or []:
        if ctx["bank_loan"] <= tier["max_loan"]:
            notes.append(
                {"code": "tier", "params": {"tier": tier["code"], "max": tier["max_loan"]}}
            )
            break

    result = NOT_ELIGIBLE if fails else MAYBE if missing else ELIGIBLE
    amount = subsidy_amount(scheme, ctx) if result != NOT_ELIGIBLE else 0
    if amount:
        notes.append({"code": "subsidy", "params": {"amount": amount}})
    return {"result": result, "reasons": fails + missing, "notes": notes, "subsidy_amount": amount}


def apply_subsidy(funding: Mapping, project_cost: int, amount: int) -> dict:
    """FR-8.4: put the subsidy in the funding plan; the bank loan covers what is left."""
    f = {**funding, "subsidy": amount, "bank_loan": {**funding["bank_loan"]}}
    rest = project_cost - f["own_contribution"] - f["shg_loan"]["amount"] - amount
    f["bank_loan"]["amount"] = max(rest, 0)
    return f
