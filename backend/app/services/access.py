"""Who can see / change which SHG (FR-1.3, BRD roles table)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import forbidden, not_found
from app.models import Shg, User
from app.models.enums import Role, ScopeType
from app.services.scope import user_scopes, visible_gp_ids


def _shg_scope_ids(db: Session, user: User) -> list[uuid.UUID]:
    return [s.scope_id for s in user_scopes(db, user) if s.scope_type == ScopeType.SHG]


def shg_filters(db: Session, user: User) -> list:
    """WHERE clauses limiting SHGs to the user's area. Bank officers see plans, not SHG lists."""
    match user.role:
        case Role.ADMIN:
            return []
        case Role.CRP:
            return [Shg.assigned_crp_id == user.id]
        case Role.GP_OFFICER | Role.BLOCK_OFFICER:
            return [Shg.gp_id.in_(visible_gp_ids(db, user) or set())]
        case Role.SHG_LEADER | Role.SHG_MEMBER:
            return [Shg.id.in_(_shg_scope_ids(db, user))]
    raise forbidden()


def get_visible_shg(db: Session, user: User, shg_id: uuid.UUID) -> Shg:
    shg = db.scalar(select(Shg).where(Shg.id == shg_id, Shg.deleted_at.is_(None),
                                      *shg_filters(db, user)))
    if not shg:
        raise not_found()
    return shg


def ensure_can_edit_shg(db: Session, user: User, shg: Shg) -> None:
    """Admin; the SHG's CRP; or a leader of this SHG."""
    ok = (
        user.role == Role.ADMIN
        or (user.role == Role.CRP and shg.assigned_crp_id == user.id)
        or (user.role == Role.SHG_LEADER and shg.id in _shg_scope_ids(db, user))
    )
    if not ok:
        raise forbidden()
