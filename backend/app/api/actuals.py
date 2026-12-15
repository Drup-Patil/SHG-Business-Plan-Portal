"""M11 plan vs actual tracking (FR-11.1 - FR-11.4)."""

import re
import uuid
from datetime import UTC, date, datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import client_ip, get_current_user
from app.core.errors import AppError, forbidden, not_found
from app.models import (
    ActualEntry,
    BusinessPlan,
    PlanMember,
    PlanStatusEvent,
    PlanVersion,
    ShgMember,
    User,
)
from app.models.enums import PlanStatus
from app.schemas.actuals import ActualIn, ActualRow, ActualsOut, MemberIncome
from app.services.audit import snapshot, write_audit
from app.services.calculations import (
    compare_actuals,
    default_member_incomes,
    is_lakhpati,
    member_incomes_last_window,
)
from app.services.export import ExportFormat, export_response
from app.services.plans import can_edit_plan, get_visible_plan
from app.services.settings import get_setting
from app.services.workflow import notify_status

router = APIRouter(prefix="/plans", tags=["actuals"])
OPEN = (PlanStatus.DISBURSED, PlanStatus.ACTIVE)
YM = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _entries(db: Session, plan_id: uuid.UUID) -> list[ActualEntry]:
    return list(
        db.scalars(
            select(ActualEntry)
            .where(ActualEntry.plan_id == plan_id, ActualEntry.deleted_at.is_(None))
            .order_by(ActualEntry.month)
        )
    )


def shg_entries(db: Session, shg_ids) -> list[dict]:
    """Every actual month of every plan of these SHGs (for Lakhpati Didi, FR-11.4)."""
    rows = db.scalars(
        select(ActualEntry)
        .join(BusinessPlan, BusinessPlan.id == ActualEntry.plan_id)
        .where(
            BusinessPlan.shg_id.in_(shg_ids),
            ActualEntry.deleted_at.is_(None),
            BusinessPlan.deleted_at.is_(None),
        )
    )
    return [{"month": e.month, "member_incomes": e.member_incomes} for e in rows]


def _build(db: Session, user: User, plan: BusinessPlan) -> ActualsOut:
    cfg = get_setting(db, "tracking")
    version = db.get(PlanVersion, plan.current_version_id)
    entries = _entries(db, plan.id)
    cmp = compare_actuals(
        (version.results or {}).get("months", []),
        [
            {
                "month": e.month,
                "revenue": e.revenue,
                "expenses": e.expenses,
                "units_produced": e.units_produced,
            }
            for e in entries
        ],
        cfg,
    )
    incomes = {e.month: e.member_incomes or {} for e in entries}
    rows = [ActualRow(**r, member_incomes=incomes.get(r["month"], {})) for r in cmp["rows"]]

    window = int(cfg["lakhpati_window_months"])
    totals = member_incomes_last_window(shg_entries(db, [plan.shg_id]), window)
    planned = {
        x["shg_member_id"]: x["monthly"]
        for x in (version.results or {}).get("income_per_member", [])
    }
    members = []
    for pm, name in db.execute(
        select(PlanMember, ShgMember.name)
        .join(ShgMember, ShgMember.id == PlanMember.shg_member_id)
        .where(PlanMember.plan_id == plan.id, PlanMember.deleted_at.is_(None))
        .order_by(ShgMember.name)
    ):
        mid = str(pm.shg_member_id)
        total = totals.get(mid, 0)
        members.append(
            MemberIncome(
                shg_member_id=pm.shg_member_id,
                name=name,
                planned_monthly=planned.get(mid),
                last_window_income=total,
                months_recorded=sum(1 for e in entries if mid in (e.member_incomes or {})),
                lakhpati=is_lakhpati(total, int(cfg["lakhpati_income"])),
            )
        )
    return ActualsOut(
        open=plan.status in OPEN,
        can_edit=plan.status in OPEN and can_edit_plan(db, user, plan),
        rows=rows,
        alert=cmp["alert"],
        alert_months=cmp["alert_months"],
        total_planned_profit=cmp["total_planned_profit"],
        total_actual_profit=cmp["total_actual_profit"],
        members=members,
        alert_profit_pct=float(cfg["alert_profit_pct"]),
        lakhpati_income=int(cfg["lakhpati_income"]),
        window_months=window,
    )


@router.get("/{plan_id}/actuals", response_model=ActualsOut)
def get_actuals(
    plan_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Plan vs actual per month, low-profit alert and income per woman (FR-11.2-11.4)."""
    return _build(db, user, get_visible_plan(db, user, plan_id))


def _ensure_can_enter(db: Session, user: User, plan: BusinessPlan) -> None:
    if not can_edit_plan(db, user, plan):
        raise forbidden()
    if plan.status not in OPEN:
        raise AppError(
            "ACTUALS_NOT_OPEN",
            "Monthly figures can be entered only after the loan is disbursed.",
            "कर्ज वितरित झाल्यानंतरच महिन्याचे आकडे भरता येतात.",
            409,
        )


@router.put("/{plan_id}/actuals/{month}", response_model=ActualsOut)
def save_actual(
    plan_id: uuid.UUID,
    month: str,
    body: ActualIn,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add or correct one month's sales, expenses, units and women's income (FR-11.1)."""
    plan = get_visible_plan(db, user, plan_id)
    _ensure_can_enter(db, user, plan)
    today = date.today()
    if not YM.match(month) or month > f"{today.year:04d}-{today.month:02d}":
        raise AppError(
            "MONTH_INVALID",
            "Choose this month or an earlier one.",
            "हा महिना किंवा आधीचा महिना निवडा.",
            422,
        )
    members = list(
        db.scalars(
            select(PlanMember).where(PlanMember.plan_id == plan.id, PlanMember.deleted_at.is_(None))
        )
    )
    if body.member_incomes is None:
        incomes = default_member_incomes(
            body.revenue,
            body.expenses,
            [{"shg_member_id": m.shg_member_id, "monthly_wage": m.monthly_wage} for m in members],
        )
    else:
        allowed = {m.shg_member_id for m in members}
        if not set(body.member_incomes) <= allowed:
            raise AppError(
                "MEMBER_NOT_IN_PLAN",
                "Income can be entered only for women working in this plan.",
                "फक्त या व्यवसायात काम करणाऱ्या महिलांचे उत्पन्न भरता येते.",
                422,
            )
        incomes = {str(k): v for k, v in body.member_incomes.items()}

    row = db.scalar(
        select(ActualEntry).where(ActualEntry.plan_id == plan.id, ActualEntry.month == month)
    )
    before = snapshot(row) if row and row.deleted_at is None else None
    if row is None:
        row = ActualEntry(plan_id=plan.id, month=month, entered_by=user.id, created_by=user.id)
        db.add(row)
    row.deleted_at = None
    row.units_produced, row.revenue, row.expenses = body.units_produced, body.revenue, body.expenses
    row.member_incomes, row.entered_by = incomes, user.id
    db.flush()
    if plan.status == PlanStatus.DISBURSED:  # first figures: the business is running
        db.add(
            PlanStatusEvent(
                plan_id=plan.id,
                from_status=plan.status,
                to_status=PlanStatus.ACTIVE,
                actor_id=user.id,
                created_by=user.id,
            )
        )
        plan.status = PlanStatus.ACTIVE
        notify_status(db, plan, PlanStatus.ACTIVE, actor_id=user.id)
    write_audit(
        db,
        actor_id=user.id,
        action="update" if before else "create",
        entity="actual_entry",
        entity_id=row.id,
        before=before,
        after=snapshot(row),
        ip=client_ip(request),
    )
    db.commit()
    return _build(db, user, plan)


@router.delete("/{plan_id}/actuals/{month}", response_model=ActualsOut)
def delete_actual(
    plan_id: uuid.UUID,
    month: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = get_visible_plan(db, user, plan_id)
    _ensure_can_enter(db, user, plan)
    row = db.scalar(
        select(ActualEntry).where(
            ActualEntry.plan_id == plan.id,
            ActualEntry.month == month,
            ActualEntry.deleted_at.is_(None),
        )
    )
    if row is None:
        raise not_found()
    row.deleted_at = datetime.now(UTC)
    write_audit(
        db,
        actor_id=user.id,
        action="delete",
        entity="actual_entry",
        entity_id=row.id,
        before=snapshot(row),
        ip=client_ip(request),
    )
    db.commit()
    return _build(db, user, plan)


@router.get("/{plan_id}/actuals/export")
def export_actuals(
    plan_id: uuid.UUID,
    request: Request,
    format: ExportFormat = "csv",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = get_visible_plan(db, user, plan_id)
    out = _build(db, user, plan)
    rows = [
        {"plan_no": plan.plan_no, **r.model_dump(mode="json", exclude={"member_incomes"})}
        for r in out.rows
    ]
    return export_response(db, user, "actuals", rows, format, client_ip(request))
