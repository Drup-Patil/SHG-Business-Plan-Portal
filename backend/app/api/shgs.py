"""M4 SHG and member profiles."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.crypto import mask_account
from app.core.db import get_db
from app.core.deps import client_ip, get_current_user, require_roles
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams, paginate
from app.core.security import utcnow
from app.models import BusinessPlan, GramPanchayat, Shg, ShgMember, User
from app.models.enums import PlanStatus, Role
from app.schemas.common import Page
from app.schemas.shg import (
    MemberCreate,
    MemberOut,
    MemberUpdate,
    ShgBase,
    ShgCreate,
    ShgOut,
    ShgUpdate,
)
from app.services.access import ensure_can_edit_shg, get_visible_shg, shg_filters
from app.services.audit import snapshot, write_audit
from app.services.export import ExportFormat, export_response
from app.services.scope import visible_gp_ids
from app.services.users import mask_mobile

router = APIRouter(tags=["shgs"])

_member_count = (select(func.count(ShgMember.id))
                 .where(ShgMember.shg_id == Shg.id, ShgMember.deleted_at.is_(None))
                 .correlate(Shg).scalar_subquery())
_plan_count = (select(func.count(BusinessPlan.id))
               .where(BusinessPlan.shg_id == Shg.id, BusinessPlan.deleted_at.is_(None))
               .correlate(Shg).scalar_subquery())
_active_count = (select(func.count(BusinessPlan.id))
                 .where(BusinessPlan.shg_id == Shg.id, BusinessPlan.deleted_at.is_(None),
                        BusinessPlan.status.in_([PlanStatus.DISBURSED, PlanStatus.ACTIVE]))
                 .correlate(Shg).scalar_subquery())

_SHG_FIELDS = [*ShgBase.model_fields, "id", "gp_id", "bank_account_masked", "assigned_crp_id"]


def _query(db: Session, user: User, gp_id: uuid.UUID | None = None, q: str | None = None):
    stmt = (select(Shg, GramPanchayat.name_mr, GramPanchayat.name_en,
                   _member_count, _plan_count, _active_count)
            .join(GramPanchayat, GramPanchayat.id == Shg.gp_id)
            .where(Shg.deleted_at.is_(None), *shg_filters(db, user)))
    if gp_id:
        stmt = stmt.where(Shg.gp_id == gp_id)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Shg.name.ilike(like), Shg.village.ilike(like)))
    return stmt.order_by(Shg.name)


def _out(row) -> ShgOut:
    shg, gp_mr, gp_en, mc, pc, ac = row
    return ShgOut(**{f: getattr(shg, f) for f in _SHG_FIELDS}, gp_name_mr=gp_mr, gp_name_en=gp_en,
                  member_count=mc, plan_count=pc, active_business_count=ac)


def _one(db: Session, user: User, shg_id: uuid.UUID) -> ShgOut:
    row = db.execute(_query(db, user).where(Shg.id == shg_id)).first()
    if not row:
        raise not_found()
    return _out(row)


@router.get("/shgs", response_model=Page[ShgOut])
def list_shgs(gp_id: uuid.UUID | None = None, q: str | None = Query(None, max_length=100),
              p: PageParams = Depends(), user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    """FR-4.4: search and filter SHGs by GP and name, within the user's area."""
    rows, total = paginate(db, _query(db, user, gp_id, q), p)
    return Page(items=[_out(r) for r in rows], total=total, page=p.page, size=p.size)


@router.get("/shgs/export")
def export_shgs(request: Request, format: ExportFormat = "csv", gp_id: uuid.UUID | None = None,
                q: str | None = None, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    rows = [_out(r).model_dump(mode="json") for r in db.execute(_query(db, user, gp_id, q))]
    return export_response(db, user, "shgs", rows, format, client_ip(request))


@router.post("/shgs", response_model=ShgOut, status_code=201)
def create_shg(body: ShgCreate, request: Request,
               user: User = Depends(require_roles(Role.CRP, Role.ADMIN)),
               db: Session = Depends(get_db)):
    if not db.get(GramPanchayat, body.gp_id):
        raise not_found()
    if user.role == Role.CRP:
        if body.gp_id not in (visible_gp_ids(db, user) or set()):
            raise AppError("GP_NOT_IN_AREA", "This GP is not in your area.",
                           "ही ग्रामपंचायत तुमच्या क्षेत्रात नाही.", 403)
        crp_id = user.id
    else:
        crp_id = body.assigned_crp_id
    data = body.model_dump(exclude={"bank_account", "assigned_crp_id"})
    shg = Shg(**data, assigned_crp_id=crp_id, created_by=user.id)
    if body.bank_account:
        shg.bank_account = body.bank_account
        shg.bank_account_masked = mask_account(body.bank_account)
    db.add(shg)
    db.flush()
    write_audit(db, actor_id=user.id, action="create", entity="shg", entity_id=shg.id,
                after=snapshot(shg), ip=client_ip(request))
    db.commit()
    return _one(db, user, shg.id)


@router.get("/shgs/{shg_id}", response_model=ShgOut)
def get_shg(shg_id: uuid.UUID, user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    """FR-4.5: SHG details with summary counts."""
    return _one(db, user, shg_id)


@router.patch("/shgs/{shg_id}", response_model=ShgOut)
def update_shg(shg_id: uuid.UUID, body: ShgUpdate, request: Request,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    shg = get_visible_shg(db, user, shg_id)
    ensure_can_edit_shg(db, user, shg)
    before = snapshot(shg)
    for k, v in body.model_dump(exclude_unset=True, exclude={"bank_account"}).items():
        setattr(shg, k, v)
    if body.bank_account:
        shg.bank_account = body.bank_account
        shg.bank_account_masked = mask_account(body.bank_account)
    write_audit(db, actor_id=user.id, action="update", entity="shg", entity_id=shg.id,
                before=before, after=snapshot(shg), ip=client_ip(request))
    db.commit()
    return _one(db, user, shg.id)


# ---- members ----

def _member_out(m: ShgMember) -> MemberOut:
    return MemberOut(
        id=m.id, shg_id=m.shg_id, name=m.name, age=m.age, education=m.education,
        skills=m.skills or [], experience=m.experience, role_in_shg=m.role_in_shg or "member",
        mobile_masked=mask_mobile(m.mobile) if m.mobile else None, has_login=m.user_id is not None,
        consent_at=m.consent_at, consent_by=m.consent_by,
    )


def _members_query(shg_id: uuid.UUID):
    return (select(ShgMember).where(ShgMember.shg_id == shg_id, ShgMember.deleted_at.is_(None))
            .order_by(ShgMember.name))


def _get_member_for_edit(db: Session, user: User, member_id: uuid.UUID) -> ShgMember:
    m = db.get(ShgMember, member_id)
    if not m or m.deleted_at:
        raise not_found()
    ensure_can_edit_shg(db, user, get_visible_shg(db, user, m.shg_id))
    return m


@router.get("/shgs/{shg_id}/members", response_model=Page[MemberOut])
def list_members(shg_id: uuid.UUID, p: PageParams = Depends(),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    get_visible_shg(db, user, shg_id)
    rows, total = paginate(db, _members_query(shg_id), p)
    return Page(items=[_member_out(r[0]) for r in rows], total=total, page=p.page, size=p.size)


@router.get("/shgs/{shg_id}/members/export")
def export_members(shg_id: uuid.UUID, request: Request, format: ExportFormat = "csv",
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    get_visible_shg(db, user, shg_id)
    rows = [_member_out(m).model_dump(mode="json") for m in db.scalars(_members_query(shg_id))]
    return export_response(db, user, "shg_members", rows, format, client_ip(request))


@router.post("/shgs/{shg_id}/members", response_model=MemberOut, status_code=201)
def add_member(shg_id: uuid.UUID, body: MemberCreate, request: Request,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-4.2 add member; FR-4.3 consent recorded with date and who captured it."""
    shg = get_visible_shg(db, user, shg_id)
    ensure_can_edit_shg(db, user, shg)
    m = ShgMember(shg_id=shg.id, created_by=user.id, **body.model_dump(exclude={"consent"}))
    if body.consent:
        m.consent_at, m.consent_by = utcnow(), user.id
    db.add(m)
    db.flush()
    write_audit(db, actor_id=user.id, action="create", entity="shg_member", entity_id=m.id,
                after=snapshot(m), ip=client_ip(request))
    db.commit()
    return _member_out(m)


@router.patch("/members/{member_id}", response_model=MemberOut)
def update_member(member_id: uuid.UUID, body: MemberUpdate, request: Request,
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    m = _get_member_for_edit(db, user, member_id)
    before = snapshot(m)
    for k, v in body.model_dump(exclude_unset=True, exclude={"consent"}).items():
        setattr(m, k, v)
    if body.consent and m.consent_at is None:
        m.consent_at, m.consent_by = utcnow(), user.id
    elif body.consent is False:
        m.consent_at, m.consent_by = None, None
    write_audit(db, actor_id=user.id, action="update", entity="shg_member", entity_id=m.id,
                before=before, after=snapshot(m), ip=client_ip(request))
    db.commit()
    return _member_out(m)


@router.delete("/members/{member_id}", status_code=204)
def delete_member(member_id: uuid.UUID, request: Request,
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Soft delete only."""
    m = _get_member_for_edit(db, user, member_id)
    m.deleted_at = utcnow()
    write_audit(db, actor_id=user.id, action="delete", entity="shg_member", entity_id=m.id,
                ip=client_ip(request))
    db.commit()
