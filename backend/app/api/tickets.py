"""Support tickets with a 48-hour response timer for the admin (FR-12.7)."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import client_ip, get_current_user
from app.core.errors import forbidden, not_found
from app.core.pagination import PageParams
from app.models import GramPanchayat, Shg, SupportTicket, User, UserScope
from app.models.enums import Role, ScopeType, TicketStatus
from app.schemas.admin import TicketIn, TicketOut, TicketUpdate
from app.schemas.common import Page
from app.services.audit import snapshot, write_audit
from app.services.export import ExportFormat, export_response
from app.services.settings import get_setting
from app.services.workflow import notify

router = APIRouter(prefix="/support-tickets", tags=["support"])
OPEN = (TicketStatus.OPEN, TicketStatus.IN_PROGRESS)


def _hours(db: Session) -> int:
    return int(get_setting(db, "support")["response_hours"])


def _query(user: User):
    q = (
        select(SupportTicket, User.name, User.role, GramPanchayat.name_mr, GramPanchayat.name_en)
        .join(User, User.id == SupportTicket.raised_by)
        .outerjoin(GramPanchayat, GramPanchayat.id == SupportTicket.gp_id)
        .where(SupportTicket.deleted_at.is_(None))
    )
    if user.role != Role.ADMIN:
        q = q.where(SupportTicket.raised_by == user.id)
    return q


def _out(row, hours: int, now: datetime) -> TicketOut:
    t, name, role, gp_mr, gp_en = row
    due = t.created_at + timedelta(hours=hours)
    return TicketOut(
        id=t.id,
        subject=t.subject,
        body=t.body,
        status=t.status,
        raised_by_name=name,
        raised_by_role=role,
        gp_name_mr=gp_mr,
        gp_name_en=gp_en,
        response=t.response,
        first_response_at=t.first_response_at,
        resolved_at=t.resolved_at,
        created_at=t.created_at,
        due_at=due,
        overdue=t.first_response_at is None and t.status in OPEN and now > due,
    )


def _user_gp(db: Session, user: User) -> uuid.UUID | None:
    for s in db.scalars(
        select(UserScope).where(UserScope.user_id == user.id, UserScope.deleted_at.is_(None))
    ):
        if s.scope_type == ScopeType.GP:
            return s.scope_id
        if s.scope_type == ScopeType.SHG and (shg := db.get(Shg, s.scope_id)):
            return shg.gp_id
    return None


@router.post("", response_model=TicketOut, status_code=201)
def raise_ticket(
    body: TicketIn,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = SupportTicket(
        raised_by=user.id,
        gp_id=_user_gp(db, user),
        subject=body.subject.strip(),
        body=body.body.strip(),
        created_by=user.id,
    )
    db.add(t)
    db.flush()
    admins = set(
        db.scalars(
            select(User.id).where(
                User.role == Role.ADMIN, User.is_active.is_(True), User.deleted_at.is_(None)
            )
        )
    )
    notify(
        db,
        admins - {user.id},
        "ticket",
        f"New support ticket: {t.subject}",
        f"नवीन मदत विनंती: {t.subject}",
        f"/admin/tickets/{t.id}",
    )
    write_audit(
        db,
        actor_id=user.id,
        action="create",
        entity="support_ticket",
        entity_id=t.id,
        after=snapshot(t),
        ip=client_ip(request),
    )
    db.commit()
    return _out(
        db.execute(_query(user).where(SupportTicket.id == t.id)).one(),
        _hours(db),
        datetime.now(UTC),
    )


def _filtered(user: User, status: TicketStatus | None, overdue_only: bool, hours: int):
    q = _query(user)
    if status:
        q = q.where(SupportTicket.status == status)
    if overdue_only:
        q = q.where(
            SupportTicket.first_response_at.is_(None),
            SupportTicket.status.in_(OPEN),
            SupportTicket.created_at < datetime.now(UTC) - timedelta(hours=hours),
        )
    return q.order_by(SupportTicket.created_at.desc())


@router.get("", response_model=Page[TicketOut])
def list_tickets(
    status: TicketStatus | None = None,
    overdue_only: bool = False,
    p: PageParams = Depends(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin sees every ticket; everyone else sees their own."""
    hours = _hours(db)
    q = _filtered(user, status, overdue_only, hours)
    total = db.scalar(select(func.count()).select_from(q.order_by(None).subquery()))
    now = datetime.now(UTC)
    rows = db.execute(q.offset((p.page - 1) * p.size).limit(p.size))
    return Page(items=[_out(r, hours, now) for r in rows], total=total, page=p.page, size=p.size)


@router.get("/export")
def export_tickets(
    request: Request,
    format: ExportFormat = "csv",
    status: TicketStatus | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hours, now = _hours(db), datetime.now(UTC)
    rows = [
        _out(r, hours, now).model_dump(mode="json")
        for r in db.execute(_filtered(user, status, False, hours))
    ]
    return export_response(db, user, "support_tickets", rows, format, client_ip(request))


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    row = db.execute(_query(user).where(SupportTicket.id == ticket_id)).first()
    if not row:
        raise not_found()
    return _out(row, _hours(db), datetime.now(UTC))


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: uuid.UUID,
    body: TicketUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin replies and changes status; the person who raised it may close it."""
    t = db.get(SupportTicket, ticket_id)
    if not t or t.deleted_at or (user.role != Role.ADMIN and t.raised_by != user.id):
        raise not_found()
    if user.role != Role.ADMIN and (
        body.response is not None or body.status != TicketStatus.CLOSED
    ):
        raise forbidden()
    before = snapshot(t)
    now = datetime.now(UTC)
    if body.response is not None:
        t.response, t.responded_by = body.response.strip(), user.id
        t.first_response_at = t.first_response_at or now
        if t.status == TicketStatus.OPEN and body.status is None:
            t.status = TicketStatus.IN_PROGRESS
    if body.status is not None:
        t.status = body.status
        if body.status in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
            t.resolved_at = t.resolved_at or now
        else:
            t.resolved_at = None
    if user.id != t.raised_by:
        notify(
            db,
            {t.raised_by},
            "ticket",
            f"Reply to your support ticket: {t.subject}",
            f"आपल्या मदत विनंतीला उत्तर: {t.subject}",
            "/support",
        )
    write_audit(
        db,
        actor_id=user.id,
        action="update",
        entity="support_ticket",
        entity_id=t.id,
        before=before,
        after=snapshot(t),
        ip=client_ip(request),
    )
    db.commit()
    return get_ticket(t.id, user, db)
