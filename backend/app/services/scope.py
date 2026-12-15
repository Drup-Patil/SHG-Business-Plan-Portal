"""Area scoping: which GPs (and so which SHGs/plans) a user may see (FR-1.3)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BankBranch, GramPanchayat, Shg, Taluka, User, UserScope
from app.models.enums import Role, ScopeType


def user_scopes(db: Session, user: User) -> list[UserScope]:
    return list(db.scalars(
        select(UserScope).where(UserScope.user_id == user.id, UserScope.deleted_at.is_(None))
    ))


def visible_gp_ids(db: Session, user: User) -> set[uuid.UUID] | None:
    """None means 'all GPs' (admin). Otherwise the set of GP ids in the user's area."""
    if user.role == Role.ADMIN:
        return None
    ids: set[uuid.UUID] = set()
    for s in user_scopes(db, user):
        match s.scope_type:
            case ScopeType.GP:
                ids.add(s.scope_id)
            case ScopeType.TALUKA:
                ids |= set(db.scalars(
                    select(GramPanchayat.id).where(GramPanchayat.taluka_id == s.scope_id)))
            case ScopeType.DISTRICT:
                ids |= set(db.scalars(
                    select(GramPanchayat.id).join(Taluka).where(Taluka.district_id == s.scope_id)))
            case ScopeType.BRANCH:
                branch = db.get(BankBranch, s.scope_id)
                ids |= set(branch.gp_ids if branch else [])
            case ScopeType.SHG:
                shg = db.get(Shg, s.scope_id)
                if shg:
                    ids.add(shg.gp_id)
    return ids
