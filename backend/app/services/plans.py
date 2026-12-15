"""Plan helpers: initial data, access, numbering, saving results."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, forbidden, not_found
from app.models import (
    BusinessPlan,
    BusinessTemplate,
    GramPanchayat,
    PlanMember,
    PlanVersion,
    Shg,
    User,
)
from app.models.enums import PlanStatus, Role, ScopeType
from app.schemas.plan import PlanData
from app.services.access import shg_filters
from app.services.calculations import assess_viability, calculate
from app.services.scope import user_scopes
from app.services.settings import get_setting
from app.services.viability_text import with_text

# Draft, returned for changes, or answering a bank query (edits there make a new version).
EDITABLE = (PlanStatus.DRAFT, PlanStatus.RETURNED, PlanStatus.BANK_QUERY)


def _next_month() -> str:
    t = date.today()
    return f"{t.year + (t.month // 12)}-{t.month % 12 + 1:02d}"


def compute(db: Session, data: dict) -> tuple[dict, dict]:
    """Returns (results, viability-with-text) for validated plan data."""
    results = calculate(data, get_setting(db, "calc"))
    viability = with_text(assess_viability(results, get_setting(db, "viability")))
    return results, viability


def initial_data(db: Session, template: BusinessTemplate | None, title: str | None) -> dict:
    """Wizard data pre-filled from a template (FR-6.2) or blank for a custom business (FR-5.5).
    Funding default: own contribution % from settings, the rest as a bank loan."""
    calc = get_setting(db, "calc")
    d = (
        template.defaults
        if template
        else {
            "unit_mr": "नग",
            "unit_en": "unit",
            "capital_items": [],
            "raw_materials": [],
            "packaging_per_unit": 0,
            "fixed_costs": [],
            "units_per_day": 1,
            "working_days": 25,
            "market_price": 0,
            "target_margin": 0.2,
            "seasonal_factors": [1.0] * 12,
            "working_capital_months": 1,
        }
    )
    bank, shg = calc["bank_loan"], calc["shg_loan"]
    data = {
        "details": {
            "title": title or (template.name_mr if template else "नवीन व्यवसाय"),
            "products": None,
            "place": None,
            "start_month": _next_month(),
            "members": [],
        },
        "capital": {"items": d["capital_items"]},
        "running": {
            "raw_materials": d["raw_materials"],
            "packaging_per_unit": d.get("packaging_per_unit", 0),
            "fixed_costs": d["fixed_costs"],
        },
        "production": {
            "unit_mr": d["unit_mr"],
            "unit_en": d["unit_en"],
            "units_per_day": d["units_per_day"],
            "working_days": d["working_days"],
            "capacity_utilisation": calc["capacity_utilisation"],
            "seasonal_factors": d.get("seasonal_factors", [1.0] * 12),
            "market_price": d["market_price"],
            "target_margin": d.get("target_margin", 0.2),
            "selling_price": d["market_price"],
            "working_capital_months": d.get("working_capital_months", 1),
        },
        "funding": {
            "own_contribution": 0,
            "subsidy": 0,
            "shg_loan": {"amount": 0, **shg},
            "bank_loan": {"amount": 0, **bank},
        },
        "market": {
            "buyers": [],
            "selling_plan": None,
            "competition": None,
            "tips": template.market_tips_mr if template else None,
        },
        "risks": {"items": [{**r, "checked": False} for r in (template.risks if template else [])]},
        "licences": {
            "items": [{**lc, "status": "needed"} for lc in (template.licences if template else [])]
        },
    }
    data = PlanData.model_validate(data).model_dump(mode="json")
    cost = calculate(data, calc)["total_project_cost"]
    own = round(cost * calc["own_contribution_pct"])
    data["funding"]["own_contribution"] = own
    data["funding"]["bank_loan"]["amount"] = max(cost - own, 0)
    return data


def next_plan_no(db: Session, gp: GramPanchayat) -> str:
    year = date.today().year
    prefix = f"BRM-{gp.code}-{year}-"
    n = (
        db.scalar(
            select(func.count())
            .select_from(BusinessPlan)
            .where(BusinessPlan.plan_no.like(f"{prefix}%"))
        )
        or 0
    )
    return f"{prefix}{n + 1:04d}"


def plan_filters(db: Session, user: User) -> list:
    """Plans visible to the user. Bank officers see plans sent to their branch."""
    if user.role == Role.ADMIN:
        return []
    if user.role == Role.BANK_OFFICER:
        branches = [s.scope_id for s in user_scopes(db, user) if s.scope_type == ScopeType.BRANCH]
        return [BusinessPlan.bank_branch_id.in_(branches)]
    return [BusinessPlan.shg_id.in_(select(Shg.id).where(*shg_filters(db, user)))]


def get_visible_plan(db: Session, user: User, plan_id: uuid.UUID) -> BusinessPlan:
    plan = db.scalar(
        select(BusinessPlan).where(
            BusinessPlan.id == plan_id, BusinessPlan.deleted_at.is_(None), *plan_filters(db, user)
        )
    )
    if not plan:
        raise not_found()
    return plan


def can_edit_plan(db: Session, user: User, plan: BusinessPlan) -> bool:
    """BRD: SHG leader of this SHG, or the SHG's CRP."""
    if user.role == Role.CRP:
        shg = db.get(Shg, plan.shg_id)
        return plan.assigned_crp_id == user.id or (
            shg is not None and shg.assigned_crp_id == user.id
        )
    if user.role == Role.SHG_LEADER:
        return any(
            s.scope_type == ScopeType.SHG and s.scope_id == plan.shg_id
            for s in user_scopes(db, user)
        )
    return False


def ensure_editable(db: Session, user: User, plan: BusinessPlan) -> None:
    if not can_edit_plan(db, user, plan):
        raise forbidden()
    if plan.status not in EDITABLE:
        raise AppError(
            "PLAN_LOCKED",
            "This plan has been submitted and cannot be edited now.",
            "हा आराखडा पाठवला आहे; आता बदल करता येणार नाही.",
            409,
        )


def editable_version(db: Session, plan: BusinessPlan, user: User) -> PlanVersion:
    """Current version, or a new version if the current one is locked (edit after
    submission creates a new version, FR-10.6)."""
    v = db.get(PlanVersion, plan.current_version_id)
    if v and not v.locked:
        return v
    nv = PlanVersion(
        plan_id=plan.id,
        version_no=(v.version_no + 1) if v else 1,
        data=dict(v.data) if v else {},
        results={},
        viability_reasons=[],
        created_by=user.id,
    )
    db.add(nv)
    db.flush()
    plan.current_version_id = nv.id
    return nv


def store_results(plan: BusinessPlan, version: PlanVersion, results: dict, viability: dict) -> None:
    version.results = {**results, "viability": viability}
    version.viability_reasons = viability["reasons"]
    plan.viability = viability["level"]
    plan.total_project_cost = results["total_project_cost"]
    plan.avg_monthly_profit = results["avg_monthly_net_profit"]
    f = version.data["funding"]
    plan.loan_amount = f["bank_loan"]["amount"] + f["shg_loan"]["amount"]
    plan.title = version.data["details"]["title"]


def sync_members(db: Session, plan: BusinessPlan, data: dict) -> None:
    """Keeps plan_member rows in step with details.members (FR-6.6)."""
    wanted = {str(m["shg_member_id"]): m for m in data["details"]["members"]}
    rows = db.scalars(select(PlanMember).where(PlanMember.plan_id == plan.id)).all()
    for row in rows:
        m = wanted.pop(str(row.shg_member_id), None)
        if m is None:
            db.delete(row)
        else:
            row.role_in_business, row.monthly_wage = (
                m.get("role_in_business"),
                m.get("monthly_wage", 0),
            )
    for sid, m in wanted.items():
        db.add(
            PlanMember(
                plan_id=plan.id,
                shg_member_id=uuid.UUID(sid),
                role_in_business=m.get("role_in_business"),
                monthly_wage=m.get("monthly_wage", 0),
            )
        )


def template_monthly_profit(defaults: dict, calc_cfg: dict) -> int | None:
    """Typical monthly profit for a template card (FR-5.1): template defaults, no loan."""
    try:
        data = {
            "details": {"title": "x", "start_month": "2027-01", "members": []},
            "capital": {"items": defaults.get("capital_items", [])},
            "running": {
                "raw_materials": defaults.get("raw_materials", []),
                "packaging_per_unit": defaults.get("packaging_per_unit", 0),
                "fixed_costs": defaults.get("fixed_costs", []),
            },
            "production": {
                **{
                    k: defaults[k]
                    for k in ("unit_mr", "unit_en", "units_per_day", "working_days", "market_price")
                },
                "capacity_utilisation": calc_cfg["capacity_utilisation"],
                "seasonal_factors": defaults.get("seasonal_factors", [1.0] * 12),
                "target_margin": defaults.get("target_margin", 0.2),
                "selling_price": defaults["market_price"],
                "working_capital_months": defaults.get("working_capital_months", 1),
            },
            "funding": {
                "own_contribution": 0,
                "subsidy": 0,
                "shg_loan": {"amount": 0, "annual_rate": 0, "tenure_months": 1},
                "bank_loan": {"amount": 0, "annual_rate": 0, "tenure_months": 1},
            },
        }
        return calculate(data, calc_cfg)["avg_monthly_net_profit"]
    except (KeyError, TypeError, ValueError):
        return None
