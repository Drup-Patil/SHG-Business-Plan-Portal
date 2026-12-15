"""M3 master data: GPs and bank branches."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_roles
from app.models import BankBranch, GramPanchayat, User
from app.models.enums import Role
from app.schemas.common import Page
from app.schemas.geo import BranchOut, GpOut
from app.services.scope import visible_gp_ids

router = APIRouter(tags=["master data"])


@router.get("/gps", response_model=Page[GpOut])
def list_gps(page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200),
             user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """GPs in the user's area."""
    q = select(GramPanchayat).where(GramPanchayat.deleted_at.is_(None))
    gp_ids = visible_gp_ids(db, user)
    if gp_ids is not None:
        q = q.where(GramPanchayat.id.in_(gp_ids))
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    items = db.scalars(q.order_by(GramPanchayat.name_en).offset((page - 1) * size).limit(size))
    return Page(items=[GpOut.model_validate(g) for g in items], total=total, page=page, size=size)


@router.get("/bank-branches", response_model=Page[BranchOut])
def list_branches(page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200),
                  _: User = Depends(require_roles(Role.CRP, Role.ADMIN)),
                  db: Session = Depends(get_db)):
    q = select(BankBranch).where(BankBranch.deleted_at.is_(None))
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    items = db.scalars(q.order_by(BankBranch.branch_name).offset((page - 1) * size).limit(size))
    return Page(items=[BranchOut.model_validate(b) for b in items], total=total, page=page,
                size=size)
