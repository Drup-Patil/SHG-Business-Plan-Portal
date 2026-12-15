"""M6 plan wizard + M7 calculation and viability engine."""

import uuid

from fastapi import APIRouter, Body, Depends, Query, Request
from pydantic import ValidationError
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import client_ip, get_current_user, require_roles
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams, paginate
from app.models import (
    BusinessPlan,
    BusinessTemplate,
    GramPanchayat,
    PlanStatusEvent,
    PlanVersion,
    Shg,
    ShgMember,
    User,
)
from app.models.enums import PlanStatus, Role, Viability
from app.schemas.common import Page
from app.schemas.plan import (
    STEP_KEYS,
    STEP_MODELS,
    CalcOut,
    CalcPreviewIn,
    PlanCard,
    PlanCreate,
    PlanData,
    PlanOut,
)
from app.services.access import ensure_can_edit_shg, get_visible_shg
from app.services.audit import write_audit
from app.services.export import ExportFormat, export_response
from app.services.plans import (
    EDITABLE,
    can_edit_plan,
    compute,
    editable_version,
    ensure_editable,
    get_visible_plan,
    initial_data,
    next_plan_no,
    plan_filters,
    store_results,
    sync_members,
)
from app.services.workflow import actor_roles, allowed_actions

router = APIRouter(prefix="/plans", tags=["plans"])
_builders = require_roles(Role.SHG_LEADER, Role.CRP)


def _query(db: Session, user: User):
    return (
        select(
            BusinessPlan,
            Shg.name,
            GramPanchayat.name_mr,
            GramPanchayat.name_en,
            BusinessTemplate.code,
        )
        .join(Shg, Shg.id == BusinessPlan.shg_id)
        .join(GramPanchayat, GramPanchayat.id == Shg.gp_id)
        .outerjoin(BusinessTemplate, BusinessTemplate.id == BusinessPlan.template_id)
        .where(BusinessPlan.deleted_at.is_(None), *plan_filters(db, user))
    )


def _card(row) -> PlanCard:
    p, shg_name, gp_mr, gp_en, code = row
    return PlanCard(
        id=p.id,
        plan_no=p.plan_no,
        title=p.title,
        status=p.status,
        viability=p.viability,
        shg_id=p.shg_id,
        shg_name=shg_name,
        gp_name_mr=gp_mr,
        gp_name_en=gp_en,
        template_code=code,
        total_project_cost=p.total_project_cost,
        avg_monthly_profit=p.avg_monthly_profit,
        loan_amount=p.loan_amount,
        updated_at=p.updated_at,
    )


def _out(db: Session, user: User, plan_id: uuid.UUID, version_no: int | None = None) -> PlanOut:
    """The plan with its current version, or (read-only) an older version (FR-10.6)."""
    row = db.execute(_query(db, user).where(BusinessPlan.id == plan_id)).first()
    if not row:
        raise not_found()
    p = row[0]
    current = db.get(PlanVersion, p.current_version_id)
    v = current
    if version_no is not None and version_no != current.version_no:
        v = db.scalar(
            select(PlanVersion).where(
                PlanVersion.plan_id == p.id, PlanVersion.version_no == version_no
            )
        )
        if v is None:
            raise not_found()
    old = v is not current
    results = dict(v.results or {})
    viability = results.pop("viability", None)
    return PlanOut(
        **_card(row).model_dump(),
        template_id=p.template_id,
        version_no=v.version_no,
        locked=v.locked,
        editable=not old and can_edit_plan(db, user, p) and p.status in EDITABLE,
        actions=[] if old else allowed_actions(p.status, actor_roles(db, user, p)),
        current_version_no=current.version_no if old else None,
        bank_branch_id=p.bank_branch_id,
        sanctioned_amount=p.sanctioned_amount,
        sanctioned_on=p.sanctioned_on,
        disbursed_amount=p.disbursed_amount,
        disbursed_on=p.disbursed_on,
        data=_normalise(v.data),
        results=results,
        viability_detail=viability,
    )


def _normalise(data: dict) -> dict:
    """Fill fields added later (e.g. steps 7-9) so older plans load with defaults."""
    try:
        return PlanData.model_validate(data).model_dump(mode="json")
    except ValidationError:
        return data


def _filtered(q, status, gp_id, shg_id, template_id, viability, search):
    if status:
        q = q.where(BusinessPlan.status == status)
    if gp_id:
        q = q.where(Shg.gp_id == gp_id)
    if shg_id:
        q = q.where(BusinessPlan.shg_id == shg_id)
    if template_id:
        q = q.where(BusinessPlan.template_id == template_id)
    if viability:
        q = q.where(BusinessPlan.viability == viability)
    if search:
        like = f"%{search.strip()}%"
        q = q.where(
            or_(
                BusinessPlan.title.ilike(like),
                BusinessPlan.plan_no.ilike(like),
                Shg.name.ilike(like),
            )
        )
    return q.order_by(BusinessPlan.updated_at.desc())


@router.post("", response_model=PlanOut, status_code=201)
def create_plan(
    body: PlanCreate,
    request: Request,
    user: User = Depends(_builders),
    db: Session = Depends(get_db),
):
    """New plan from a template, a copy of an existing plan (FR-6.7), or blank (custom)."""
    shg = get_visible_shg(db, user, body.shg_id)
    ensure_can_edit_shg(db, user, shg)
    template = None
    if body.copy_from_plan_id:
        src = get_visible_plan(db, user, body.copy_from_plan_id)
        data = dict(db.get(PlanVersion, src.current_version_id).data)
        data["details"] = {
            **data["details"],
            "members": [],
            "title": body.title or data["details"]["title"],
        }
        template_id = src.template_id
    else:
        if body.template_id:
            template = db.get(BusinessTemplate, body.template_id)
            if not template or template.deleted_at or not template.is_active:
                raise not_found()
        data = initial_data(db, template, body.title)
        template_id = template.id if template else None
    gp = db.get(GramPanchayat, shg.gp_id)
    plan = BusinessPlan(
        plan_no=next_plan_no(db, gp),
        shg_id=shg.id,
        template_id=template_id,
        title=data["details"]["title"],
        status=PlanStatus.DRAFT,
        assigned_crp_id=shg.assigned_crp_id,
        created_by=user.id,
    )
    db.add(plan)
    db.flush()
    version = PlanVersion(
        plan_id=plan.id,
        version_no=1,
        data=data,
        results={},
        viability_reasons=[],
        created_by=user.id,
    )
    db.add(version)
    db.flush()
    plan.current_version_id = version.id
    store_results(plan, version, *compute(db, data))
    db.add(
        PlanStatusEvent(
            plan_id=plan.id, to_status=PlanStatus.DRAFT, actor_id=user.id, created_by=user.id
        )
    )
    write_audit(
        db,
        actor_id=user.id,
        action="create",
        entity="business_plan",
        entity_id=plan.id,
        after={"plan_no": plan.plan_no, "template_id": str(template_id) if template_id else None},
        ip=client_ip(request),
    )
    db.commit()
    return _out(db, user, plan.id)


@router.get("", response_model=Page[PlanCard])
def list_plans(
    status: PlanStatus | None = None,
    gp_id: uuid.UUID | None = None,
    shg_id: uuid.UUID | None = None,
    template_id: uuid.UUID | None = None,
    viability: Viability | None = None,
    q: str | None = Query(None, max_length=100),
    p: PageParams = Depends(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows, total = paginate(
        db, _filtered(_query(db, user), status, gp_id, shg_id, template_id, viability, q), p
    )
    return Page(items=[_card(r) for r in rows], total=total, page=p.page, size=p.size)


@router.get("/export")
def export_plans(
    request: Request,
    format: ExportFormat = "csv",
    status: PlanStatus | None = None,
    gp_id: uuid.UUID | None = None,
    shg_id: uuid.UUID | None = None,
    template_id: uuid.UUID | None = None,
    viability: Viability | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = _filtered(_query(db, user), status, gp_id, shg_id, template_id, viability, None)
    rows = [_card(r).model_dump(mode="json") for r in db.execute(q)]
    return export_response(db, user, "plans", rows, format, client_ip(request))


@router.get("/{plan_id}", response_model=PlanOut)
def get_plan(
    plan_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return _out(db, user, plan_id)


@router.put("/{plan_id}/steps/{step_key}", response_model=PlanOut)
def save_step(
    plan_id: uuid.UUID,
    step_key: str,
    request: Request,
    body: dict = Body(...),
    user: User = Depends(_builders),
    db: Session = Depends(get_db),
):
    """Auto-save one wizard step (FR-6.3). Recalculates and stores results."""
    if step_key not in STEP_KEYS:
        raise not_found()
    plan = get_visible_plan(db, user, plan_id)
    ensure_editable(db, user, plan)
    model = STEP_MODELS[step_key]
    try:
        section = model.model_validate(body).model_dump(mode="json") if model else body
    except ValidationError as e:
        raise AppError(
            "PLAN_INVALID", "Some plan values are not valid.", "आराखड्यातील काही आकडे चुकीचे आहेत.", 422
        ) from e
    version = editable_version(db, plan, user)
    if step_key == "details":
        _check_members(db, plan, section)
    before = version.data.get(step_key)
    data = {**version.data, step_key: section}
    try:
        data = PlanData.model_validate(data).model_dump(mode="json")
    except ValidationError as e:
        raise AppError(
            "PLAN_INVALID", "Some plan values are not valid.", "आराखड्यातील काही आकडे चुकीचे आहेत.", 422
        ) from e
    version.data = data
    store_results(plan, version, *compute(db, data))
    if step_key == "details":
        sync_members(db, plan, data)
    write_audit(
        db,
        actor_id=user.id,
        action="update",
        entity="plan_version",
        entity_id=version.id,
        before={step_key: before},
        after={step_key: section},
        ip=client_ip(request),
    )
    db.commit()
    return _out(db, user, plan.id)


def _check_members(db: Session, plan: BusinessPlan, section: dict) -> None:
    ids = [uuid.UUID(m["shg_member_id"]) for m in section["members"]]
    if not ids:
        return
    ok = db.scalars(
        select(ShgMember.id).where(
            ShgMember.id.in_(ids), ShgMember.shg_id == plan.shg_id, ShgMember.deleted_at.is_(None)
        )
    ).all()
    if len(set(ok)) != len(set(ids)):
        raise AppError(
            "MEMBER_NOT_IN_SHG",
            "Selected members must belong to this SHG.",
            "निवडलेले सदस्य याच बचत गटाचे असावेत.",
            422,
        )


@router.post("/{plan_id}/calculate", response_model=CalcOut)
def calculate_plan(
    plan_id: uuid.UUID,
    body: CalcPreviewIn | None = None,
    user: User = Depends(_builders),
    db: Session = Depends(get_db),
):
    """Runs calculations + viability (FR-7.1). With `data`: live preview of unsaved wizard
    values, nothing stored. Without: recalculates the saved version and stores the results."""
    plan = get_visible_plan(db, user, plan_id)
    if body and body.data:
        results, viability = compute(db, body.data.model_dump(mode="json"))
        return CalcOut(results=results, viability=viability)
    version = db.get(PlanVersion, plan.current_version_id)
    results, viability = compute(db, version.data)
    if can_edit_plan(db, user, plan) and not version.locked:
        store_results(plan, version, results, viability)
        db.commit()
    return CalcOut(results=results, viability=viability)
