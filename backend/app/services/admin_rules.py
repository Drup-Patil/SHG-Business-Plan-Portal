"""Checks for admin-edited data: scheme rules and settings values (pure)."""

from app.models.enums import TemplateCategory

MONEY = "money"
# Every rule key the matcher understands (services/schemes.py) and its kind.
RULE_KEYS: dict[str, str] = {
    "categories": "categories",
    "categories_maybe": "categories",
    "min_project_cost": MONEY,
    "max_project_cost": MONEY,
    "max_project_cost_by_category": "category_money",
    "applicant_types": "applicant_types",
    "new_unit_only": "bool",
    "min_shg_age_months": "int",
    "repayment_ok": "repayment",
    "repayment_maybe": "repayment",
    "max_bank_loan": MONEY,
    "max_shg_loan": MONEY,
    "tiers": "tiers",
    "subsidy_base": "subsidy_base",
    "grant_amount": MONEY,
}
CATEGORIES = {c.value for c in TemplateCategory}
APPLICANTS = {"shg", "individual_woman", "group"}
REPAYMENT = {"regular", "irregular", "overdue", "none"}


def _int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def rule_errors(rules: dict) -> list[str]:
    """Problems with a scheme's rules, as short codes like 'max_bank_loan:not_money'."""
    errs = []
    for k, v in rules.items():
        kind = RULE_KEYS.get(k)
        ok = True
        if kind is None:
            errs.append(f"{k}:unknown")
            continue
        if kind == MONEY or kind == "int":
            ok = _int(v)
        elif kind == "bool":
            ok = isinstance(v, bool)
        elif kind == "categories":
            ok = isinstance(v, list) and set(v) <= CATEGORIES
        elif kind == "applicant_types":
            ok = isinstance(v, list) and set(v) <= APPLICANTS
        elif kind == "repayment":
            ok = isinstance(v, list) and set(v) <= REPAYMENT
        elif kind == "category_money":
            ok = isinstance(v, dict) and set(v) <= CATEGORIES and all(_int(x) for x in v.values())
        elif kind == "subsidy_base":
            ok = v in ("project_cost", "capital_cost")
        elif kind == "tiers":
            ok = isinstance(v, list) and all(
                isinstance(t, dict) and isinstance(t.get("code"), str) and _int(t.get("max_loan"))
                for t in v
            )
        if not ok:
            errs.append(f"{k}:invalid")
    return errs


def _same_shape(default, value) -> bool:
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, int | float):
        if not isinstance(value, int | float) or isinstance(value, bool) or value < 0:
            return False
        # Defaults written as fractions (rates, shares such as 0.7 = 70%) must stay within 0..1.
        return not (isinstance(default, float) and default <= 1 and value > 1)
    if isinstance(default, list):
        return (
            isinstance(value, list)
            and len(value) == len(default)
            and all(_same_shape(d, v) for d, v in zip(default, value, strict=True))
        )
    if isinstance(default, dict):
        return (
            isinstance(value, dict)
            and set(value) == set(default)
            and all(_same_shape(default[k], value[k]) for k in default)
        )
    return isinstance(value, type(default))


def setting_errors(defaults: dict, value: dict) -> list[str]:
    """A settings value must have exactly the default's keys, with numbers where numbers are."""
    errs = [f"{k}:unknown" for k in value if k not in defaults]
    errs += [f"{k}:missing" for k in defaults if k not in value]
    errs += [
        f"{k}:invalid" for k in defaults if k in value and not _same_shape(defaults[k], value[k])
    ]
    if not errs:
        # Green threshold must be stricter than the Red one.
        for green, red, higher_is_better in _ORDERED:
            if green in value and red in value:
                ok = value[green] >= value[red] if higher_is_better else value[green] <= value[red]
                if not ok:
                    errs.append(f"{green}:order")
    return errs


_ORDERED = [
    ("dscr_green", "dscr_red", True),
    ("payback_green_months", "payback_red_months", False),
    ("price_above_market_green", "price_above_market_red", False),
]
