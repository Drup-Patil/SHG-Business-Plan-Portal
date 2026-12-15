"""M10 review and bank workflow: status changes, timeline, comments, versions (FR-10.1-10.7)."""

import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.plans import _out
from app.core.db import get_db
from app.core.deps import client_ip, get_current_user
from app.core.errors import forbidden, not_found
from app.models import PlanComment, PlanStatusEvent, PlanVersion, User
from app.schemas.plan import STEP_KEYS, PlanOut
from app.schemas.workflow import CommentIn, CommentOut, EventOut, StatusIn, VersionCard
from app.services.audit import write_audit
from app.services.export import ExportFormat, export_response
from app.services.plans import get_visible_plan
from app.services.workflow import BANK, BUILDER, actor_roles, apply_action, notify_comment

router = APIRouter(prefix="/plans", tags=["workflow"])


@router.post("/{plan_id}/status", response_model=PlanOut)
def change_status(
    plan_id: uuid.UUID,
    body: StatusIn,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit, return, approve, send to bank, bank review / query / sanction / reject /
    disburse. `PlanOut.actions` lists what the caller may do now."""
    plan = get_visible_plan(db, user, plan_id)
    payload = body.model_dump(exclude={"action"})
    apply_action(db, user, plan, body.action, payload, client_ip(request))
    db.commit()
    return _out(db, user, plan.id)


def _events(db: Session, plan_id: uuid.UUID) -> list[EventOut]:
    rows = db.execute(
        select(PlanStatusEvent, User.name, User.role)
        .join(User, User.id == PlanStatusEvent.actor_id)
        .where(PlanStatusEvent.plan_id == plan_id)
        .order_by(PlanStatusEvent.event_at, PlanStatusEvent.created_at)
    )
    return [
        EventOut(
            id=e.id,
            from_status=e.from_status,
            to_status=e.to_status,
            actor_name=name,
            actor_role=role.value,
            remark=e.remark,
            amount=e.sanctioned_amount,
            event_at=e.event_at,
        )
        for e, name, role in rows
    ]


@router.get("/{plan_id}/timeline", response_model=list[EventOut])
def timeline(
    plan_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Every status change with who, when and remark (FR-10.5)."""
    return _events(db, get_visible_plan(db, user, plan_id).id)


@router.get("/{plan_id}/timeline/export")
def export_timeline(
    plan_id: uuid.UUID,
    request: Request,
    format: ExportFormat = "csv",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = get_visible_plan(db, user, plan_id)
    rows = [{"plan_no": plan.plan_no, **e.model_dump(mode="json")} for e in _events(db, plan.id)]
    return export_response(db, user, "plan_timeline", rows, format, client_ip(request))


# ---------- comments (FR-10.2) ----------
@router.get("/{plan_id}/comments", response_model=list[CommentOut])
def list_comments(
    plan_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    plan = get_visible_plan(db, user, plan_id)
    rows = db.execute(
        select(PlanComment, User.name, User.role, PlanVersion.version_no)
        .join(User, User.id == PlanComment.author_id)
        .join(PlanVersion, PlanVersion.id == PlanComment.version_id)
        .where(PlanComment.plan_id == plan.id, PlanComment.deleted_at.is_(None))
        .order_by(PlanComment.created_at)
    )
    return [
        CommentOut(
            id=c.id,
            step_key=c.step_key,
            body=c.body,
            author_name=name,
            author_role=role.value,
            version_no=vno,
            resolved=c.resolved,
            created_at=c.created_at,
        )
        for c, name, role, vno in rows
    ]


@router.post("/{plan_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(
    plan_id: uuid.UUID,
    body: CommentIn,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """CRP (or the group, or the bank officer handling it) comments on the plan or one step."""
    plan = get_visible_plan(db, user, plan_id)
    if not actor_roles(db, user, plan) & {BUILDER, BANK}:
        raise forbidden()
    if body.step_key is not None and body.step_key not in STEP_KEYS:
        raise not_found()
    c = PlanComment(
        plan_id=plan.id,
        version_id=plan.current_version_id,
        step_key=body.step_key,
        author_id=user.id,
        body=body.body.strip(),
        created_by=user.id,
    )
    db.add(c)
    db.flush()
    notify_comment(db, plan, user.id)
    write_audit(
        db,
        actor_id=user.id,
        action="create",
        entity="plan_comment",
        entity_id=c.id,
        after={"plan_id": str(plan.id), "step_key": body.step_key},
        ip=client_ip(request),
    )
    db.commit()
    v = db.get(PlanVersion, plan.current_version_id)
    return CommentOut(
        id=c.id,
        step_key=c.step_key,
        body=c.body,
        author_name=user.name,
        author_role=user.role.value,
        version_no=v.version_no,
        resolved=False,
        created_at=c.created_at,
    )


@router.post("/{plan_id}/comments/{comment_id}/resolve", status_code=204)
def resolve_comment(
    plan_id: uuid.UUID,
    comment_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The group marks a comment as done."""
    plan = get_visible_plan(db, user, plan_id)
    if BUILDER not in actor_roles(db, user, plan):
        raise forbidden()
    c = db.get(PlanComment, comment_id)
    if c is None or c.plan_id != plan.id or c.deleted_at is not None:
        raise not_found()
    c.resolved = True
    write_audit(
        db,
        actor_id=user.id,
        action="update",
        entity="plan_comment",
        entity_id=c.id,
        after={"resolved": True},
        ip=client_ip(request),
    )
    db.commit()


# ---------- versions (FR-10.6) ----------
@router.get("/{plan_id}/versions", response_model=list[VersionCard])
def list_versions(
    plan_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    plan = get_visible_plan(db, user, plan_id)
    rows = db.execute(
        select(PlanVersion, User.name)
        .outerjoin(User, User.id == PlanVersion.created_by)
        .where(PlanVersion.plan_id == plan.id)
        .order_by(PlanVersion.version_no.desc())
    )
    out = []
    for v, name in rows:
        res = v.results or {}
        out.append(
            VersionCard(
                version_no=v.version_no,
                locked=v.locked,
                created_at=v.created_at,
                created_by_name=name,
                viability=(res.get("viability") or {}).get("level"),
                total_project_cost=res.get("total_project_cost"),
                current=v.id == plan.current_version_id,
            )
        )
    return out


@router.get("/{plan_id}/versions/{version_no}", response_model=PlanOut)
def get_version(
    plan_id: uuid.UUID,
    version_no: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """One version, read-only."""
    return _out(db, user, get_visible_plan(db, user, plan_id).id, version_no)
