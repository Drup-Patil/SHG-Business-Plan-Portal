"""Admin: users, roles and areas (FR-12.5)."""

import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.crypto import hash_mobile, normalize_mobile
from app.core.db import get_db
from app.core.deps import client_ip, require_roles
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams
from app.core.passwords import hash_password
from app.models import BankBranch, District, GramPanchayat, Shg, Taluka, User, UserScope
from app.models.enums import Role, ScopeType
from app.schemas.admin import (
    Option,
    ScopeIn,
    ScopeOptions,
    ScopeOut,
    UserAdminOut,
    UserCreate,
    UserUpdate,
)
from app.schemas.auth import PasswordResetIn
from app.schemas.common import Page
from app.services.audit import snapshot, write_audit
from app.services.export import ExportFormat, export_response
from app.services.users import mask_mobile

router = APIRouter(prefix="/admin/users", tags=["admin"])
_admin = require_roles(Role.ADMIN)

# Which kind of area each role is given (FR-1.3).
ROLE_SCOPES: dict[Role, set[ScopeType]] = {
    Role.ADMIN: set(),
    Role.BLOCK_OFFICER: {ScopeType.TALUKA, ScopeType.DISTRICT},
    Role.GP_OFFICER: {ScopeType.GP},
    Role.CRP: {ScopeType.GP},
    Role.BANK_OFFICER: {ScopeType.BRANCH},
    Role.SHG_LEADER: {ScopeType.SHG},
    Role.SHG_MEMBER: {ScopeType.SHG},
}
_MODEL = {
    ScopeType.DISTRICT: District,
    ScopeType.TALUKA: Taluka,
    ScopeType.GP: GramPanchayat,
    ScopeType.BRANCH: BankBranch,
    ScopeType.SHG: Shg,
}
OTP_ROLES = {Role.SHG_LEADER, Role.SHG_MEMBER}


def _label(db: Session, st: ScopeType, sid: uuid.UUID) -> tuple[str, str]:
    obj = db.get(_MODEL[st], sid)
    if obj is None:
        return "—", "—"
    if st == ScopeType.BRANCH:
        name = f"{obj.bank_name} – {obj.branch_name}"
        return name, name
    if st == ScopeType.SHG:
        return obj.name, obj.name
    return obj.name_mr, obj.name_en


def _out(db: Session, u: User) -> UserAdminOut:
    scopes = db.scalars(
        select(UserScope).where(UserScope.user_id == u.id, UserScope.deleted_at.is_(None))
    )
    return UserAdminOut(
        id=u.id,
        name=u.name,
        mobile_masked=mask_mobile(u.mobile),
        role=u.role,
        language=u.language,
        is_active=u.is_active,
        uses_otp=u.uses_otp,
        last_login_at=u.last_login_at,
        created_at=u.created_at,
        scopes=[
            ScopeOut(
                scope_type=s.scope_type,
                scope_id=s.scope_id,
                **dict(
                    zip(("label_mr", "label_en"), _label(db, s.scope_type, s.scope_id), strict=True)
                ),
            )
            for s in scopes
        ],
    )


def _bad(code: str, en: str, mr: str, status: int = 422) -> AppError:
    return AppError(code, en, mr, status)


def _check_scopes(db: Session, role: Role, scopes: list[ScopeIn]) -> None:
    allowed = ROLE_SCOPES[role]
    for s in scopes:
        if s.scope_type not in allowed:
            raise _bad(
                "SCOPE_NOT_FOR_ROLE",
                "This area type does not fit the role.",
                "हा क्षेत्र प्रकार या भूमिकेसाठी नाही.",
            )
        obj = db.get(_MODEL[s.scope_type], s.scope_id)
        if obj is None or obj.deleted_at is not None:
            raise not_found()
    if allowed and not scopes:
        raise _bad("SCOPE_REQUIRED", "Choose the user's area.", "वापरकर्त्याचे क्षेत्र निवडा.")


def _set_scopes(db: Session, user: User, scopes: list[ScopeIn], actor: User) -> None:
    for s in db.scalars(
        select(UserScope).where(UserScope.user_id == user.id, UserScope.deleted_at.is_(None))
    ):
        db.delete(s)
    db.flush()
    for s in {(x.scope_type, x.scope_id) for x in scopes}:
        db.add(UserScope(user_id=user.id, scope_type=s[0], scope_id=s[1], created_by=actor.id))


def _filtered(db: Session, role: Role | None, q: str | None, active: bool | None):
    stmt = select(User).where(User.deleted_at.is_(None))
    if role:
        stmt = stmt.where(User.role == role)
    if active is not None:
        stmt = stmt.where(User.is_active.is_(active))
    if q and q.strip():
        term = q.strip()
        digits = normalize_mobile(term)
        conds = [User.name.ilike(f"%{term}%")]
        if len(digits) == 10:
            conds.append(User.mobile_hash == hash_mobile(digits))
        stmt = stmt.where(or_(*conds))
    return stmt


@router.get("", response_model=Page[UserAdminOut])
def list_users(
    role: Role | None = None,
    q: str | None = None,
    active: bool | None = None,
    p: PageParams = Depends(),
    _: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    stmt = _filtered(db, role, q, active)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(User.role, User.name).offset((p.page - 1) * p.size).limit(p.size)
    )
    return Page(items=[_out(db, u) for u in rows], total=total, page=p.page, size=p.size)


@router.get("/export")
def export_users(
    request: Request,
    format: ExportFormat = "csv",
    role: Role | None = None,
    active: bool | None = None,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    rows = []
    for u in db.scalars(_filtered(db, role, None, active).order_by(User.role, User.name)):
        o = _out(db, u)
        rows.append(
            {
                "name": o.name,
                "mobile": o.mobile_masked,
                "role": o.role.value,
                "active": o.is_active,
                "areas": "; ".join(s.label_en for s in o.scopes),
                "last_login_at": o.last_login_at.isoformat() if o.last_login_at else None,
            }
        )
    return export_response(db, admin, "users", rows, format, client_ip(request))


@router.get("/scope-options", response_model=ScopeOptions)
def scope_options(_: User = Depends(_admin), db: Session = Depends(get_db)):
    """Areas an admin can give a user."""

    def opts(model, order):
        return [
            Option(id=x.id, name_mr=x.name_mr, name_en=x.name_en)
            for x in db.scalars(select(model).where(model.deleted_at.is_(None)).order_by(order))
        ]

    return ScopeOptions(
        district=opts(District, District.name_en),
        taluka=opts(Taluka, Taluka.name_en),
        gp=opts(GramPanchayat, GramPanchayat.name_en),
        branch=[
            Option(
                id=b.id,
                name_mr=f"{b.bank_name} – {b.branch_name}",
                name_en=f"{b.bank_name} – {b.branch_name}",
            )
            for b in db.scalars(
                select(BankBranch)
                .where(BankBranch.deleted_at.is_(None))
                .order_by(BankBranch.branch_name)
            )
        ],
        shg=[
            Option(id=s.id, name_mr=s.name, name_en=s.name)
            for s in db.scalars(select(Shg).where(Shg.deleted_at.is_(None)).order_by(Shg.name))
        ],
    )


@router.get("/{user_id}", response_model=UserAdminOut)
def get_user(user_id: uuid.UUID, _: User = Depends(_admin), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u or u.deleted_at:
        raise not_found()
    return _out(db, u)


@router.post("", response_model=UserAdminOut, status_code=201)
def create_user(
    body: UserCreate, request: Request, admin: User = Depends(_admin), db: Session = Depends(get_db)
):
    mobile = normalize_mobile(body.mobile)
    if len(mobile) != 10 or mobile[0] not in "6789":
        raise _bad("MOBILE_INVALID", "Enter a 10-digit mobile number.", "१० अंकी मोबाईल नंबर लिहा.")
    if db.scalar(select(User).where(User.mobile_hash == hash_mobile(mobile))):
        raise _bad(
            "MOBILE_TAKEN",
            "A user with this mobile number already exists.",
            "या मोबाईल नंबरचा वापरकर्ता आधीच आहे.",
            409,
        )
    if body.role not in OTP_ROLES and not body.password:
        raise _bad(
            "PASSWORD_REQUIRED",
            "Staff need a password (8 or more characters).",
            "कर्मचाऱ्यांना पासवर्ड हवा (किमान ८ अक्षरे).",
        )
    _check_scopes(db, body.role, body.scopes)
    u = User(
        mobile=mobile,
        mobile_hash=hash_mobile(mobile),
        name=body.name.strip(),
        role=body.role,
        language=body.language,
        created_by=admin.id,
        password_hash=None if body.role in OTP_ROLES else hash_password(body.password),
    )
    db.add(u)
    db.flush()
    _set_scopes(db, u, body.scopes, admin)
    write_audit(
        db,
        actor_id=admin.id,
        action="create",
        entity="user",
        entity_id=u.id,
        after={**snapshot(u), "scopes": [s.model_dump(mode="json") for s in body.scopes]},
        ip=client_ip(request),
    )
    db.commit()
    return _out(db, u)


@router.patch("/{user_id}", response_model=UserAdminOut)
def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    request: Request,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u or u.deleted_at:
        raise not_found()
    if u.id == admin.id and (body.is_active is False or (body.role and body.role != Role.ADMIN)):
        raise _bad(
            "SELF_LOCKOUT",
            "You cannot deactivate yourself or remove your own admin role.",
            "आपण स्वतःला निष्क्रिय करू शकत नाही किंवा स्वतःची प्रशासक भूमिका काढू शकत नाही.",
            409,
        )
    before = {**snapshot(u), "scopes": [s.model_dump(mode="json") for s in _out(db, u).scopes]}
    role = body.role or u.role
    if body.role and body.role != u.role:
        if (u.role in OTP_ROLES) != (body.role in OTP_ROLES):
            raise _bad(
                "ROLE_LOGIN_TYPE",
                "Cannot switch between OTP (SHG women) and staff roles.",
                "OTP (बचत गट महिला) आणि कर्मचारी भूमिकांमध्ये बदल करता येत नाही.",
                409,
            )
        if body.scopes is None:
            raise _bad("SCOPE_REQUIRED", "Choose the user's area.", "वापरकर्त्याचे क्षेत्र निवडा.")
    if body.scopes is not None:
        _check_scopes(db, role, body.scopes)
        _set_scopes(db, u, body.scopes, admin)
    if body.name:
        u.name = body.name.strip()
    if body.language:
        u.language = body.language
    u.role = role
    if body.is_active is not None and body.is_active != u.is_active:
        u.is_active = body.is_active
        if not body.is_active:
            u.token_version += 1  # signs the user out everywhere
    db.flush()
    write_audit(
        db,
        actor_id=admin.id,
        action="update",
        entity="user",
        entity_id=u.id,
        before=before,
        after=snapshot(u),
        ip=client_ip(request),
    )
    db.commit()
    return _out(db, u)


@router.post("/{user_id}/reset-password")
def reset_password(
    user_id: uuid.UUID,
    body: PasswordResetIn,
    request: Request,
    admin: User = Depends(_admin),
    db: Session = Depends(get_db),
) -> dict:
    user = db.get(User, user_id)
    if not user or user.deleted_at:
        raise not_found()
    if user.uses_otp:
        raise AppError(
            "OTP_USER",
            "SHG women log in with OTP; no password.",
            "बचत गट महिला OTP ने लॉगिन करतात; पासवर्ड नाही.",
            400,
        )
    user.password_hash = hash_password(body.new_password)
    user.failed_logins, user.locked_until = 0, None
    user.token_version += 1
    write_audit(
        db,
        actor_id=admin.id,
        action="password_reset",
        entity="user",
        entity_id=user.id,
        ip=client_ip(request),
    )
    db.commit()
    return {"ok": True}
