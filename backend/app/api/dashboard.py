"""M12 dashboard for GP, block and ZP officers (FR-12.1 - FR-12.4). Area-scoped."""

import uuid
from collections import defaultdict
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import client_ip, require_roles
from app.models import (
    ActualEntry,
    BusinessPlan,
    BusinessTemplate,
    GramPanchayat,
    PlanStatusEvent,
    PlanVersion,
    Shg,
    User,
)
from app.models.enums import PlanStatus as S
from app.models.enums import Role, Viability
from app.services.access import shg_filters
from app.services.calculations import is_lakhpati, member_incomes_last_window
from app.services.export import ExportFormat, export_response
from app.services.plans import plan_filters
from app.services.scope import visible_gp_ids
from app.services.settings import get_setting

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
_officers = require_roles(Role.GP_OFFICER, Role.BLOCK_OFFICER, Role.ADMIN)

# Funnel stages and how far each status has gone (FR-12.2).
FUNNEL = [S.DRAFT, S.SUBMITTED, S.CRP_APPROVED, S.SENT_TO_BANK, S.SANCTIONED, S.DISBURSED]
RANK = {
    S.DRAFT: 0,
    S.SUBMITTED: 1,
    S.RETURNED: 1,
    S.CRP_APPROVED: 2,
    S.SENT_TO_BANK: 3,
    S.BANK_REVIEW: 3,
    S.BANK_QUERY: 3,
    S.REJECTED: 3,
    S.SANCTIONED: 4,
    S.DISBURSED: 5,
    S.ACTIVE: 5,
    S.CLOSED: 5,
}


class Filters:
    def __init__(
        self,
        gp_id: uuid.UUID | None = None,
        template_id: uuid.UUID | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ):
        self.gp_id, self.template_id, self.date_from, self.date_to = (
            gp_id,
            template_id,
            date_from,
            date_to,
        )


def _plans_q(db: Session, user: User, f: Filters):
    q = (
        select(BusinessPlan, Shg.gp_id)
        .join(Shg, Shg.id == BusinessPlan.shg_id)
        .where(BusinessPlan.deleted_at.is_(None), *plan_filters(db, user))
    )
    if f.gp_id:
        q = q.where(Shg.gp_id == f.gp_id)
    if f.template_id:
        q = q.where(BusinessPlan.template_id == f.template_id)
    if f.date_from:
        q = q.where(BusinessPlan.created_at >= datetime.combine(f.date_from, time.min))
    if f.date_to:
        q = q.where(
            BusinessPlan.created_at < datetime.combine(f.date_to + timedelta(days=1), time.min)
        )
    return q


class Cards(BaseModel):
    shgs: int
    plans: int
    by_status: dict[str, int]
    green: int
    yellow: int
    red: int
    viable_share: float | None  # green / plans past draft
    requested: int
    sanctioned: int
    disbursed: int
    active: int
    lakhpati: int
    women_tracked: int


class GpRow(BaseModel):
    gp_id: uuid.UUID
    name_mr: str
    name_en: str
    plans: int
    green: int
    yellow: int
    red: int


class TypeRow(BaseModel):
    template_id: uuid.UUID | None
    name_mr: str | None
    name_en: str | None
    plans: int


class FunnelRow(BaseModel):
    status: str
    count: int


class IncomeRow(BaseModel):
    month: str
    planned_profit: int
    actual_profit: int
    plans: int


class DashboardOut(BaseModel):
    cards: Cards
    by_gp: list[GpRow]
    by_type: list[TypeRow]
    funnel: list[FunnelRow]
    income: list[IncomeRow]


@router.get("/summary", response_model=DashboardOut)
def summary(
    f: Filters = Depends(),
    user: User = Depends(_officers),
    db: Session = Depends(get_db),
):
    """Cards, plans by GP and business type, funnel, plan vs actual income (FR-12.1, 12.2)."""
    rows = db.execute(_plans_q(db, user, f)).all()
    plans = [p for p, _ in rows]
    ids = [p.id for p in plans]
    past_draft = [p for p in plans if p.status != S.DRAFT]
    lv = defaultdict(int)
    for p in plans:
        if p.viability:
            lv[p.viability] += 1
    green_past = sum(1 for p in past_draft if p.viability == Viability.GREEN)

    # Lakhpati Didi: incomes of women in the filtered plans' SHGs (FR-11.4)
    cfg = get_setting(db, "tracking")
    entries = (
        db.scalars(
            select(ActualEntry).where(
                ActualEntry.plan_id.in_(ids), ActualEntry.deleted_at.is_(None)
            )
        ).all()
        if ids
        else []
    )
    totals = member_incomes_last_window(
        [{"month": e.month, "member_incomes": e.member_incomes} for e in entries],
        int(cfg["lakhpati_window_months"]),
    )
    shg_q = (
        select(func.count())
        .select_from(Shg)
        .where(Shg.deleted_at.is_(None), *shg_filters(db, user))
    )
    if f.gp_id:
        shg_q = shg_q.where(Shg.gp_id == f.gp_id)

    cards = Cards(
        shgs=db.scalar(shg_q) or 0,
        plans=len(plans),
        by_status={s.value: sum(1 for p in plans if p.status == s) for s in S},
        green=lv[Viability.GREEN],
        yellow=lv[Viability.YELLOW],
        red=lv[Viability.RED],
        viable_share=round(green_past / len(past_draft), 3) if past_draft else None,
        requested=sum(p.loan_amount or 0 for p in past_draft),
        sanctioned=sum(p.sanctioned_amount or 0 for p in plans),
        disbursed=sum(p.disbursed_amount or 0 for p in plans),
        active=sum(1 for p in plans if p.status == S.ACTIVE),
        lakhpati=sum(1 for v in totals.values() if is_lakhpati(v, int(cfg["lakhpati_income"]))),
        women_tracked=len(totals),
    )

    # by GP: every GP in the user's area, even with no plans
    gp_ids = visible_gp_ids(db, user)
    gq = select(GramPanchayat).where(GramPanchayat.deleted_at.is_(None))
    if gp_ids is not None:
        gq = gq.where(GramPanchayat.id.in_(gp_ids))
    if f.gp_id:
        gq = gq.where(GramPanchayat.id == f.gp_id)
    by_gp = []
    for g in db.scalars(gq.order_by(GramPanchayat.name_en)):
        mine = [p for p, gid in rows if gid == g.id]
        by_gp.append(
            GpRow(
                gp_id=g.id,
                name_mr=g.name_mr,
                name_en=g.name_en,
                plans=len(mine),
                green=sum(1 for p in mine if p.viability == Viability.GREEN),
                yellow=sum(1 for p in mine if p.viability == Viability.YELLOW),
                red=sum(1 for p in mine if p.viability == Viability.RED),
            )
        )

    counts = defaultdict(int)
    for p in plans:
        counts[p.template_id] += 1
    names = (
        {
            t.id: t
            for t in db.scalars(
                select(BusinessTemplate).where(BusinessTemplate.id.in_([k for k in counts if k]))
            )
        }
        if counts
        else {}
    )
    by_type = sorted(
        (
            TypeRow(
                template_id=k,
                name_mr=names[k].name_mr if k in names else None,
                name_en=names[k].name_en if k in names else None,
                plans=n,
            )
            for k, n in counts.items()
        ),
        key=lambda r: -r.plans,
    )

    reached = {p.id: RANK[p.status] for p in plans}
    if ids:
        for pid, st in db.execute(
            select(PlanStatusEvent.plan_id, PlanStatusEvent.to_status).where(
                PlanStatusEvent.plan_id.in_(ids)
            )
        ):
            reached[pid] = max(reached[pid], RANK[st])
    funnel = [
        FunnelRow(status=s.value, count=sum(1 for r in reached.values() if r >= i))
        for i, s in enumerate(FUNNEL)
    ]

    # plan vs actual profit, summed per month over plans with figures (FR-12.2)
    income: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    by_plan = defaultdict(list)
    for e in entries:
        by_plan[e.plan_id].append(e)
    plan_by_id = {p.id: p for p in plans}
    for pid, es in by_plan.items():
        v = db.get(PlanVersion, plan_by_id[pid].current_version_id)
        planned = {m["ym"]: m["net_profit"] for m in (v.results or {}).get("months", [])}
        for e in es:
            row = income[e.month]
            row[0] += planned.get(e.month, 0)
            row[1] += e.revenue - e.expenses
            row[2] += 1
    return DashboardOut(
        cards=cards,
        by_gp=by_gp,
        by_type=by_type,
        funnel=funnel,
        income=[
            IncomeRow(month=m, planned_profit=a, actual_profit=b, plans=n)
            for m, (a, b, n) in sorted(income.items())
        ],
    )


@router.get("/export")
def export(
    request: Request,
    format: ExportFormat = "csv",
    f: Filters = Depends(),
    user: User = Depends(_officers),
    db: Session = Depends(get_db),
):
    """The filtered plans with key figures, as CSV or JSON (FR-12.4)."""
    q = (
        _plans_q(db, user, f)
        .add_columns(GramPanchayat.name_en, Shg.name)
        .join(GramPanchayat, GramPanchayat.id == Shg.gp_id)
        .order_by(BusinessPlan.created_at)
    )
    rows = [
        {
            "plan_no": p.plan_no,
            "title": p.title,
            "shg": shg,
            "gp": gp,
            "status": p.status.value,
            "viability": p.viability.value if p.viability else None,
            "project_cost_rs": (p.total_project_cost or 0) / 100,
            "loan_requested_rs": (p.loan_amount or 0) / 100,
            "sanctioned_rs": (p.sanctioned_amount or 0) / 100,
            "disbursed_rs": (p.disbursed_amount or 0) / 100,
            "created_at": p.created_at.isoformat(),
        }
        for p, _gid, gp, shg in db.execute(q)
    ]
    return export_response(db, user, "dashboard_plans", rows, format, client_ip(request))
