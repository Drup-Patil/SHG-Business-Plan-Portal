"""All business calculations (BRD 'Business rules and calculations').

Pure functions: no database access. Money is integer paise; quantities and rates may be
fractional. Values are rounded half-up to whole paise at line level only.

Assumptions where the BRD is silent (all thresholds/rates come from the settings table):
- Units sold = units produced each month (no stock build-up).
- Month i uses capacity utilisation of its project year and the seasonal factor of its
  calendar month (counted from the plan's start month).
- Member wages from the plan are added to fixed monthly costs (so they are a real cost).
- Loans repay with EMI from month 1 (no moratorium). Interest = bank loan + SHG loan.
- Working capital = year-1 monthly running cost (no seasonality) x working-capital months.
- Payback uses the average monthly net profit over the 36-month projection.
- Average DSCR = sum(net profit + depreciation + interest) / sum(principal + interest)
  over months that have a repayment; no loan means the DSCR rule passes.
"""

from collections.abc import Iterable, Mapping
from decimal import ROUND_HALF_UP, Decimal

MONTHS = 36
LEVELS = ("green", "yellow", "red")


def _d(x) -> Decimal:
    return x if isinstance(x, Decimal) else Decimal(str(x))


def _r(x) -> int:
    """Round half-up to a whole number (paise)."""
    return int(_d(x).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _r1(x) -> float:
    return float(_d(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def line_total(qty, rate_paise: int) -> int:
    """qty x rate, rounded half-up to whole paise."""
    return _r(_d(qty) * rate_paise)


def total_capital_cost(items: Iterable[Mapping]) -> int:
    """Sum(machinery) + Sum(setup) + Sum(licences) + Sum(other fixed items), each qty x rate."""
    return sum(line_total(i["qty"], i["rate"]) for i in items)


def capital_by_kind(items: Iterable[Mapping]) -> dict[str, int]:
    out = {"machinery": 0, "setup": 0, "licence": 0, "other": 0}
    for i in items:
        out[i["kind"]] = out.get(i["kind"], 0) + line_total(i["qty"], i["rate"])
    return out


def monthly_depreciation(items: Iterable[Mapping], rates: Mapping[str, float]) -> int:
    """Straight-line: sum(item cost x annual rate of its kind) / 12."""
    yearly = sum(_d(line_total(i["qty"], i["rate"])) * _d(rates.get(i["kind"], 0)) for i in items)
    return _r(yearly / 12)


def variable_cost_per_unit(raw_materials: Iterable[Mapping], packaging_per_unit: int) -> Decimal:
    """Sum(raw material qty x rate) + packaging per unit (kept exact, not rounded)."""
    return (
        sum((_d(m["qty_per_unit"]) * m["rate"] for m in raw_materials), Decimal(0))
        + packaging_per_unit
    )


def emi(principal: int, annual_rate: float, months: int) -> int:
    """EMI = P r (1+r)^n / ((1+r)^n - 1), r = annual rate / 12."""
    if principal <= 0 or months <= 0:
        return 0
    r = _d(annual_rate) / 12
    if r == 0:
        return _r(_d(principal) / months)
    f = (1 + r) ** months
    return _r(_d(principal) * r * f / (f - 1))


def repayment_schedule(principal: int, annual_rate: float, months: int) -> list[dict]:
    """Month-wise opening balance, interest, principal, closing balance (paise).
    The last instalment clears any rounding remainder so the loan closes at exactly 0."""
    rows: list[dict] = []
    if principal <= 0 or months <= 0:
        return rows
    pay = emi(principal, annual_rate, months)
    r = _d(annual_rate) / 12
    bal = principal
    for m in range(1, months + 1):
        interest = _r(bal * r)
        princ = bal if m == months else min(bal, pay - interest)
        rows.append(
            {
                "month": m,
                "opening": bal,
                "interest": interest,
                "principal": princ,
                "emi": interest + princ,
                "closing": bal - princ,
            }
        )
        bal -= princ
    return rows


def _month_label(start_month: str, i: int) -> str:
    y, m = (int(x) for x in start_month.split("-"))
    total = (m - 1) + i
    return f"{y + total // 12:04d}-{total % 12 + 1:02d}"


def calculate(data: Mapping, cfg: Mapping) -> dict:
    """Full plan figures and 36-month projection from validated plan data (see PlanData)."""
    capital_items = data["capital"]["items"]
    running = data["running"]
    prod = data["production"]
    funding = data["funding"]
    details = data["details"]
    members = details.get("members", [])

    cap_total = total_capital_cost(capital_items)
    wages = sum(m.get("monthly_wage", 0) for m in members)
    fixed = sum(f["monthly"] for f in running["fixed_costs"]) + wages
    vcu = variable_cost_per_unit(running["raw_materials"], running["packaging_per_unit"])
    util = prod["capacity_utilisation"]
    base_units = _d(prod["units_per_day"]) * prod["working_days"]  # at 100% capacity

    units_y1 = base_units * _d(util[0])
    running_y1 = _r(units_y1 * vcu) + fixed
    working_capital = running_y1 * prod["working_capital_months"]
    project_cost = cap_total + working_capital
    cost_per_unit = _r(_d(running_y1) / units_y1) if units_y1 > 0 else None
    price = prod["selling_price"]
    suggested = _r(_d(cost_per_unit) * (1 + _d(prod["target_margin"]))) if cost_per_unit else None
    dep = monthly_depreciation(capital_items, cfg["depreciation_rates"])

    bank, shg = funding["bank_loan"], funding["shg_loan"]
    sched_bank = repayment_schedule(bank["amount"], bank["annual_rate"], bank["tenure_months"])
    sched_shg = repayment_schedule(shg["amount"], shg["annual_rate"], shg["tenure_months"])

    start = details.get("start_month") or "2027-04"
    start_idx = int(start.split("-")[1]) - 1
    seasonal = prod["seasonal_factors"]
    months: list[dict] = []
    for i in range(MONTHS):
        units = (
            base_units * _d(util[min(i // 12, len(util) - 1)]) * _d(seasonal[(start_idx + i) % 12])
        )
        variable = _r(units * vcu)
        revenue = _r(units * price)
        interest = principal = 0
        for s in (sched_bank, sched_shg):
            if i < len(s):
                interest += s[i]["interest"]
                principal += s[i]["principal"]
        net = revenue - variable - fixed - dep - interest
        months.append(
            {
                "month": i + 1,
                "ym": _month_label(start, i),
                "units": _r1(units),
                "revenue": revenue,
                "running_cost": variable + fixed,
                "depreciation": dep,
                "interest": interest,
                "principal": principal,
                "net_profit": net,
            }
        )

    years = []
    for y in range(MONTHS // 12):
        chunk = months[y * 12 : (y + 1) * 12]
        years.append(
            {
                "year": y + 1,
                **{
                    k: sum(m[k] for m in chunk)
                    for k in (
                        "revenue",
                        "running_cost",
                        "depreciation",
                        "interest",
                        "principal",
                        "net_profit",
                    )
                },
                "units": _r1(sum(_d(m["units"]) for m in chunk)),
            }
        )

    total_net = sum(m["net_profit"] for m in months)
    avg_profit = _r(_d(total_net) / MONTHS)
    with_debt = [m for m in months if m["principal"] + m["interest"] > 0]
    dscr = None
    if with_debt:
        num = sum(m["net_profit"] + m["depreciation"] + m["interest"] for m in with_debt)
        den = sum(m["principal"] + m["interest"] for m in with_debt)
        dscr = float((_d(num) / den).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    margin = _d(price) - vcu
    breakeven = _r1(_d(fixed) / margin) if margin > 0 else None
    payback = _r1(_d(project_cost) / avg_profit) if avg_profit > 0 else None
    n_members = len(members)
    share = _r(_d(avg_profit) / n_members) if n_members else None

    means = funding["own_contribution"] + funding.get("subsidy", 0) + bank["amount"] + shg["amount"]
    return {
        "total_capital_cost": cap_total,
        "capital_by_kind": capital_by_kind(capital_items),
        "working_capital": working_capital,
        "total_project_cost": project_cost,
        "variable_cost_per_unit": _r(vcu),
        "fixed_monthly_costs": fixed,
        "member_wages": wages,
        "units_per_month_y1": _r1(units_y1),
        "monthly_running_cost_y1": running_y1,
        "cost_per_unit": cost_per_unit,
        "suggested_price": suggested,
        "selling_price": price,
        "market_price": prod["market_price"],
        "monthly_revenue_y1": _r(units_y1 * price),
        "monthly_depreciation": dep,
        "emi_bank": emi(bank["amount"], bank["annual_rate"], bank["tenure_months"]),
        "emi_shg": emi(shg["amount"], shg["annual_rate"], shg["tenure_months"]),
        "avg_monthly_net_profit": avg_profit,
        "payback_months": payback,
        "breakeven_units_per_month": breakeven,
        "avg_dscr": dscr,
        "means_of_finance": means,
        "funding_gap": project_cost - means,
        "income_per_member": [
            {"shg_member_id": str(m["shg_member_id"]), "monthly": share + m.get("monthly_wage", 0)}
            for m in members
        ]
        if share is not None
        else [],
        "profit_share_per_member": share,
        "months": months,
        "years": years,
        "repayment_schedule": sched_bank,
        "repayment_schedule_shg": sched_shg,
    }


def _worse(a: str, b: str) -> str:
    return a if LEVELS.index(a) >= LEVELS.index(b) else b


def assess_viability(r: Mapping, v: Mapping) -> dict:
    """Green / Yellow / Red with the reasons that triggered it (FR-7.3) and up to 3
    suggestions from a rule table (FR-7.4). Returns codes + params; text is added by the
    caller in Marathi and English. `v` = viability thresholds from settings."""
    reasons: list[dict] = []

    def add(code: str, level: str, **params):
        reasons.append({"code": code, "level": level, "params": params})

    months = r["months"]
    late = [
        m["month"] for m in months if m["net_profit"] < 0 and m["month"] > v["red_loss_after_month"]
    ]
    early = [
        m["month"]
        for m in months
        if m["net_profit"] < 0
        and v["green_profit_from_month"] <= m["month"] <= v["red_loss_after_month"]
    ]
    if late:
        add("loss_after_month", "red", month=late[0], after=v["red_loss_after_month"])
    elif early:
        add("loss_early", "yellow", month=early[0])

    dscr = r["avg_dscr"]
    if dscr is not None:
        if dscr < v["dscr_red"]:
            add("dscr_low", "red", dscr=dscr, min=v["dscr_red"])
        elif dscr < v["dscr_green"]:
            add("dscr_moderate", "yellow", dscr=dscr, min=v["dscr_green"])

    pb = r["payback_months"]
    if pb is None:
        add("no_profit", "red")
    elif pb > v["payback_red_months"]:
        add("payback_long", "red", months=pb, max=v["payback_red_months"])
    elif pb > v["payback_green_months"]:
        add("payback_moderate", "yellow", months=pb, max=v["payback_green_months"])

    price, cpu, market = r["selling_price"], r["cost_per_unit"], r["market_price"]
    if cpu is not None and price < cpu:
        add("price_below_cost", "red", price=price, cost=cpu)
    if market:
        above = (_d(price) - market) / market
        pct = _r1(above * 100)
        if above > _d(v["price_above_market_red"]):
            add("price_far_above_market", "red", pct=pct, market=market)
        elif above > _d(v["price_above_market_green"]):
            add("price_above_market", "yellow", pct=pct, market=market)

    level = "green"
    for x in reasons:
        level = _worse(level, x["level"])

    rules = {
        "price_below_cost": ("raise_price", {"min_price": cpu}),
        "no_profit": ("raise_price_or_cut_cost", {}),
        "loss_after_month": ("raise_sales_or_cut_cost", {}),
        "loss_early": ("raise_sales_or_cut_cost", {}),
        "dscr_low": ("smaller_loan_longer_tenure", {}),
        "dscr_moderate": ("smaller_loan_longer_tenure", {}),
        "payback_long": ("reduce_investment", {}),
        "payback_moderate": ("reduce_investment", {}),
        "price_far_above_market": ("lower_price", {"market": market}),
        "price_above_market": ("lower_price", {"market": market}),
    }
    suggestions: list[dict] = []
    for x in sorted(reasons, key=lambda x: -LEVELS.index(x["level"])):
        code, params = rules[x["code"]]
        if code not in [s["code"] for s in suggestions]:
            suggestions.append({"code": code, "params": params})
    return {"level": level, "reasons": reasons, "suggestions": suggestions[:3]}


# ---------- M11 plan vs actual (FR-11.2 - FR-11.4) ----------
# Actual profit = sales - expenses, where expenses are everything the group paid that month
# (raw material, wages, rent, electricity, loan interest). Each actual month is compared with
# the same calendar month (YYYY-MM) in the plan's 36-month projection.


def _next_ym(ym: str) -> str:
    y, m = int(ym[:4]), int(ym[5:7])
    return f"{y + m // 12:04d}-{m % 12 + 1:02d}"


def default_member_incomes(revenue: int, expenses: int, members: list[Mapping]) -> dict[str, int]:
    """Each working woman's income for a month: her wage plus an equal share of the profit
    (a loss is shared too). members: [{shg_member_id, monthly_wage}]."""
    if not members:
        return {}
    share = _d(revenue - expenses) / len(members)
    return {str(m["shg_member_id"]): _r(share + m.get("monthly_wage", 0)) for m in members}


def compare_actuals(plan_months: list[Mapping], actuals: list[Mapping], cfg: Mapping) -> dict:
    """Per-month plan vs actual with variance, and the low-profit alert.

    actuals: [{month: 'YYYY-MM', revenue, expenses, units_produced}] (paise).
    A month is 'below' when actual profit < alert_profit_pct x planned profit (planned profit
    > 0), or below a planned loss. Alert when the latest `alert_months` recorded months are
    consecutive calendar months and all below.
    """
    pct = _d(cfg["alert_profit_pct"])
    plan = {m["ym"]: m for m in plan_months}
    rows = []
    for a in sorted(actuals, key=lambda x: x["month"]):
        p = plan.get(a["month"])
        actual_profit = a["revenue"] - a["expenses"]
        planned_profit = p["net_profit"] if p else None
        variance = None if p is None else actual_profit - planned_profit
        variance_pct = (
            _r1(_d(variance) * 100 / abs(planned_profit)) if p and planned_profit else None
        )
        if p is None:
            below = False
        elif planned_profit > 0:
            below = _d(actual_profit) < pct * planned_profit
        else:
            below = actual_profit < planned_profit
        rows.append(
            {
                "month": a["month"],
                "planned_revenue": p["revenue"] if p else None,
                "actual_revenue": a["revenue"],
                "planned_profit": planned_profit,
                "actual_profit": actual_profit,
                "actual_expenses": a["expenses"],
                "planned_units": p["units"] if p else None,
                "actual_units": a.get("units_produced", 0),
                "variance": variance,
                "variance_pct": variance_pct,
                "below": below,
            }
        )
    n = int(cfg["alert_months"])
    tail = rows[-n:] if n > 0 else []
    consecutive = len(tail) == n and all(
        _next_ym(tail[i]["month"]) == tail[i + 1]["month"] for i in range(len(tail) - 1)
    )
    alert = consecutive and all(r["below"] for r in tail)
    with_plan = [r for r in rows if r["planned_profit"] is not None]
    return {
        "rows": rows,
        "alert": alert,
        "alert_months": [r["month"] for r in tail] if alert else [],
        "total_planned_profit": sum(r["planned_profit"] for r in with_plan),
        "total_actual_profit": sum(r["actual_profit"] for r in with_plan),
    }


def member_incomes_last_window(entries: list[Mapping], window: int) -> dict[str, int]:
    """Income per woman over her last `window` recorded months (FR-11.4).

    entries: [{month, member_incomes: {member_id: paise}}] from all her group's plans; two
    plans in the same month are added together and count as one month.
    """
    by_member: dict[str, dict[str, int]] = {}
    for e in entries:
        for mid, amt in (e.get("member_incomes") or {}).items():
            months = by_member.setdefault(str(mid), {})
            months[e["month"]] = months.get(e["month"], 0) + int(amt)
    return {
        mid: sum(months[m] for m in sorted(months)[-window:]) for mid, months in by_member.items()
    }


def is_lakhpati(income: int, threshold: int) -> bool:
    return income >= threshold
