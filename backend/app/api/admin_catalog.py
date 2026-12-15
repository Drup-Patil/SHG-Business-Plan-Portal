"""Admin: schemes and rules, settings, GPs and bank branches, audit log (FR-12.5, FR-12.6)."""

import uuid
from datetime import UTC, date, datetime, time, timedelta

from fastapi import APIRouter, Body, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import client_ip, require_roles
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams
from app.models import AuditLog, BankBranch, GramPanchayat, Scheme, Setting, User
from app.models.enums import Role
from app.schemas.admin import AuditOut, BranchIn, GpUpdate, SchemeAdminOut, SchemeIn, SettingOut
from app.schemas.common import Page
from app.schemas.geo import BranchOut, GpOut
from app.services.admin_rules import rule_errors, setting_errors
from app.services.audit import snapshot, write_audit
from app.services.export import ExportFormat, export_response
from app.services.settings import DEFAULTS, get_setting

router = APIRouter(prefix="/admin", tags=["admin"])
_admin = require_roles(Role.ADMIN)


def _invalid(errs: list[str]) -> AppError:
    return AppError(
        "VALUES_INVALID",
        "Some values are not valid: " + ", ".join(errs),
        "काही मूल्ये चुकीची आहेत: " + ", ".join(errs),
        422,
    )


# ---------- schemes ----------
def _scheme_out(s: Scheme) -> SchemeAdminOut:
    return SchemeAdminOut(
        id=s.id,
        code=s.code,
        name_mr=s.name_mr,
        name_en=s.name_en,
        description_mr=s.description_mr,
        description_en=s.description_en,
        official_url=s.official_url,
        rules=s.rules or {},
        subsidy_pct=float(s.subsidy_pct or 0),
        subsidy_cap=s.subsidy_cap,
        own_contribution_pct=float(s.own_contribution_pct or 0),
        documents=s.documents or [],
        is_active=s.is_active,
        updated_at=s.updated_at,
    )


@router.get("/schemes", response_model=list[SchemeAdminOut])
def list_schemes(_: User = Depends(_admin), db: Session = Depends(get_db)):
    q = select(Scheme).where(Scheme.deleted_at.is_(None)).order_by(Scheme.code)
    return [_scheme_out(s) for s in db.scalars(q)]


@router.get("/schemes/export")
def export_schemes(
    request: Request,
    format: ExportFormat = "csv",
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    rows = [
        {
            **_scheme_out(s).model_dump(mode="json", exclude={"rules", "documents"}),
            "rules": str(s.rules),
        }
        for s in db.scalars(select(Scheme).where(Scheme.deleted_at.is_(None)).order_by(Scheme.code))
    ]
    return export_response(db, admin, "schemes", rows, format, client_ip(request))


@router.get("/schemes/{scheme_id}", response_model=SchemeAdminOut)
def get_scheme(scheme_id: uuid.UUID, _: User = Depends(_admin), db: Session = Depends(get_db)):
    s = db.get(Scheme, scheme_id)
    if not s or s.deleted_at:
        raise not_found()
    return _scheme_out(s)


def _apply_scheme(db: Session, s: Scheme, body: SchemeIn) -> None:
    if errs := rule_errors(body.rules):
        raise _invalid(errs)
    clash = db.scalar(select(Scheme).where(Scheme.code == body.code, Scheme.id != s.id))
    if clash:
        raise AppError(
            "CODE_TAKEN",
            "Another scheme already uses this code.",
            "हा कोड दुसऱ्या योजनेसाठी वापरला आहे.",
            409,
        )
    for k, v in body.model_dump(mode="json").items():
        setattr(s, k, v)


@router.post("/schemes", response_model=SchemeAdminOut, status_code=201)
def create_scheme(
    body: SchemeIn, request: Request, admin: User = Depends(_admin), db: Session = Depends(get_db)
):
    s = Scheme(created_by=admin.id)
    _apply_scheme(db, s, body)
    db.add(s)
    db.flush()
    write_audit(
        db,
        actor_id=admin.id,
        action="create",
        entity="scheme",
        entity_id=s.id,
        after=snapshot(s),
        ip=client_ip(request),
    )
    db.commit()
    return _scheme_out(s)


@router.put("/schemes/{scheme_id}", response_model=SchemeAdminOut)
def update_scheme(
    scheme_id: uuid.UUID,
    body: SchemeIn,
    request: Request,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    s = db.get(Scheme, scheme_id)
    if not s or s.deleted_at:
        raise not_found()
    before = snapshot(s)
    _apply_scheme(db, s, body)
    db.flush()
    write_audit(
        db,
        actor_id=admin.id,
        action="update",
        entity="scheme",
        entity_id=s.id,
        before=before,
        after=snapshot(s),
        ip=client_ip(request),
    )
    db.commit()
    return _scheme_out(s)


@router.delete("/schemes/{scheme_id}", status_code=204)
def delete_scheme(
    scheme_id: uuid.UUID,
    request: Request,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    s = db.get(Scheme, scheme_id)
    if not s or s.deleted_at:
        raise not_found()
    s.deleted_at, s.is_active = datetime.now(UTC), False
    write_audit(
        db,
        actor_id=admin.id,
        action="delete",
        entity="scheme",
        entity_id=s.id,
        before=snapshot(s),
        ip=client_ip(request),
    )
    db.commit()


# ---------- settings ----------
@router.get("/settings", response_model=list[SettingOut])
def list_settings(_: User = Depends(_admin), db: Session = Depends(get_db)):
    rows = {r.key: r for r in db.scalars(select(Setting).where(Setting.deleted_at.is_(None)))}
    return [
        SettingOut(
            key=k,
            value=get_setting(db, k),
            defaults=d,
            description=rows[k].description if k in rows else None,
            updated_at=rows[k].updated_at if k in rows else None,
        )
        for k, d in DEFAULTS.items()
    ]


@router.put("/settings/{key}", response_model=SettingOut)
def update_setting(
    key: str,
    request: Request,
    value: dict = Body(...),
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    """Thresholds and defaults used by the calculations (CLAUDE.md rule 3)."""
    if key not in DEFAULTS:
        raise not_found()
    if errs := setting_errors(DEFAULTS[key], value):
        raise _invalid(errs)
    row = db.scalar(select(Setting).where(Setting.key == key))
    before = get_setting(db, key)
    if row is None:
        row = Setting(key=key, value=value, description=f"{key} settings", created_by=admin.id)
        db.add(row)
    row.value, row.deleted_at = value, None
    db.flush()
    write_audit(
        db,
        actor_id=admin.id,
        action="update",
        entity="setting",
        entity_id=row.id,
        before={key: before},
        after={key: value},
        ip=client_ip(request),
    )
    db.commit()
    return SettingOut(
        key=key,
        value=value,
        defaults=DEFAULTS[key],
        description=row.description,
        updated_at=row.updated_at,
    )


# ---------- GPs and bank branches ----------
@router.patch("/gps/{gp_id}", response_model=GpOut)
def update_gp(
    gp_id: uuid.UUID,
    body: GpUpdate,
    request: Request,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    g = db.get(GramPanchayat, gp_id)
    if not g or g.deleted_at:
        raise not_found()
    before = snapshot(g)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(g, k, v)
    db.flush()
    write_audit(
        db,
        actor_id=admin.id,
        action="update",
        entity="gram_panchayat",
        entity_id=g.id,
        before=before,
        after=snapshot(g),
        ip=client_ip(request),
    )
    db.commit()
    return GpOut.model_validate(g)


def _branch_apply(db: Session, b: BankBranch, body: BranchIn) -> None:
    if db.scalar(select(BankBranch).where(BankBranch.ifsc == body.ifsc, BankBranch.id != b.id)):
        raise AppError(
            "IFSC_TAKEN",
            "A branch with this IFSC already exists.",
            "हा IFSC असलेली शाखा आधीच आहे.",
            409,
        )
    gps = set(db.scalars(select(GramPanchayat.id).where(GramPanchayat.id.in_(body.gp_ids))))
    if gps != set(body.gp_ids):
        raise not_found()
    b.bank_name, b.branch_name, b.ifsc, b.gp_ids = (
        body.bank_name,
        body.branch_name,
        body.ifsc,
        list(body.gp_ids),
    )


@router.post("/bank-branches", response_model=BranchOut, status_code=201)
def create_branch(
    body: BranchIn, request: Request, admin: User = Depends(_admin), db: Session = Depends(get_db)
):
    b = BankBranch(created_by=admin.id)
    _branch_apply(db, b, body)
    db.add(b)
    db.flush()
    write_audit(
        db,
        actor_id=admin.id,
        action="create",
        entity="bank_branch",
        entity_id=b.id,
        after=snapshot(b),
        ip=client_ip(request),
    )
    db.commit()
    return BranchOut.model_validate(b)


@router.put("/bank-branches/{branch_id}", response_model=BranchOut)
def update_branch(
    branch_id: uuid.UUID,
    body: BranchIn,
    request: Request,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    b = db.get(BankBranch, branch_id)
    if not b or b.deleted_at:
        raise not_found()
    before = snapshot(b)
    _branch_apply(db, b, body)
    db.flush()
    write_audit(
        db,
        actor_id=admin.id,
        action="update",
        entity="bank_branch",
        entity_id=b.id,
        before=before,
        after=snapshot(b),
        ip=client_ip(request),
    )
    db.commit()
    return BranchOut.model_validate(b)


@router.delete("/bank-branches/{branch_id}", status_code=204)
def delete_branch(
    branch_id: uuid.UUID,
    request: Request,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    b = db.get(BankBranch, branch_id)
    if not b or b.deleted_at:
        raise not_found()
    b.deleted_at = datetime.now(UTC)
    write_audit(
        db,
        actor_id=admin.id,
        action="delete",
        entity="bank_branch",
        entity_id=b.id,
        before=snapshot(b),
        ip=client_ip(request),
    )
    db.commit()


# ---------- audit log (FR-12.6) ----------
def _audit_q(actor_id, action, entity, date_from, date_to):
    q = select(AuditLog, User.name, User.role).outerjoin(User, User.id == AuditLog.actor_id)
    if actor_id:
        q = q.where(AuditLog.actor_id == actor_id)
    if action:
        q = q.where(AuditLog.action == action)
    if entity:
        q = q.where(AuditLog.entity == entity)
    if date_from:
        q = q.where(AuditLog.at >= datetime.combine(date_from, time.min))
    if date_to:
        q = q.where(AuditLog.at < datetime.combine(date_to + timedelta(days=1), time.min))
    return q.order_by(AuditLog.at.desc())


def _audit_out(a: AuditLog, name, role) -> AuditOut:
    return AuditOut(
        id=a.id,
        at=a.at,
        actor_id=a.actor_id,
        actor_name=name,
        actor_role=role.value if role else None,
        action=a.action,
        entity=a.entity,
        entity_id=a.entity_id,
        before=a.before,
        after=a.after,
        ip=a.ip,
    )


@router.get("/audit-log", response_model=Page[AuditOut])
def audit_log(
    actor_id: uuid.UUID | None = None,
    action: str | None = None,
    entity: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    p: PageParams = Depends(),
    _: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    """Logins, data changes and exports (FR-12.6)."""
    q = _audit_q(actor_id, action, entity, date_from, date_to)
    total = db.scalar(select(func.count()).select_from(q.order_by(None).subquery()))
    rows = db.execute(q.offset((p.page - 1) * p.size).limit(p.size))
    return Page(items=[_audit_out(*r) for r in rows], total=total, page=p.page, size=p.size)


@router.get("/audit-log/facets")
def audit_facets(_: User = Depends(_admin), db: Session = Depends(get_db)) -> dict:
    """Distinct actions and entities for the filter lists."""
    return {
        "actions": sorted(db.scalars(select(AuditLog.action).distinct())),
        "entities": sorted(db.scalars(select(AuditLog.entity).distinct())),
    }


@router.get("/audit-log/export")
def export_audit(
    request: Request,
    format: ExportFormat = "csv",
    actor_id: uuid.UUID | None = None,
    action: str | None = None,
    entity: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    q = _audit_q(actor_id, action, entity, date_from, date_to).limit(50_000)
    rows = [_audit_out(*r).model_dump(mode="json") for r in db.execute(q)]
    if format == "csv":
        rows = [{**r, "before": str(r["before"]), "after": str(r["after"])} for r in rows]
    return export_response(db, admin, "audit_log", rows, format, client_ip(request))
