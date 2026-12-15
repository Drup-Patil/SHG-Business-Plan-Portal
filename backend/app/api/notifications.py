"""In-app notifications for the signed-in user (FR-10.7)."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.errors import not_found
from app.core.pagination import PageParams
from app.models import Notification, User
from app.schemas.common import Page
from app.schemas.workflow import NotificationOut

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _mine(user: User):
    return Notification.user_id == user.id, Notification.deleted_at.is_(None)


@router.get("", response_model=Page[NotificationOut])
def my_notifications(
    unread_only: bool = False,
    p: PageParams = Depends(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = select(Notification).where(*_mine(user))
    if unread_only:
        q = q.where(Notification.read_at.is_(None))
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(
        q.order_by(Notification.created_at.desc()).offset((p.page - 1) * p.size).limit(p.size)
    )
    items = [NotificationOut.model_validate(n, from_attributes=True) for n in rows]
    return Page(items=items, total=total, page=p.page, size=p.size)


@router.get("/unread-count")
def unread_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(*_mine(user), Notification.read_at.is_(None))
    )
    return {"unread": n or 0}


@router.post("/{notification_id}/read", status_code=204)
def mark_read(
    notification_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.get(Notification, notification_id)
    if n is None or n.user_id != user.id:
        raise not_found()
    n.read_at = n.read_at or datetime.now(UTC)
    db.commit()


@router.post("/read-all", status_code=204)
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(
        update(Notification)
        .where(*_mine(user), Notification.read_at.is_(None))
        .values(read_at=datetime.now(UTC))
    )
    db.commit()
