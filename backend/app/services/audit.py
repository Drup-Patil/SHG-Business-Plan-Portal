"""Audit trail helper: call on every data change, login and export (CLAUDE.md rule 4)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.crypto import EncryptedString
from app.models import AuditLog

_SKIP = {"created_at", "updated_at"}


def _jsonable(v):
    if isinstance(v, uuid.UUID | datetime | date | Decimal):
        return str(v)
    if isinstance(v, Enum):
        return v.value
    if isinstance(v, list | tuple):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {k: _jsonable(x) for k, x in v.items()}
    return v


def snapshot(obj) -> dict:
    """Model -> dict for before/after. Encrypted columns are replaced by '***'."""
    out = {}
    for col in inspect(obj).mapper.columns:
        if col.key in _SKIP:
            continue
        val = getattr(obj, col.key)
        out[col.key] = "***" if isinstance(col.type, EncryptedString) and val else _jsonable(val)
    return out


def write_audit(
    db: Session,
    *,
    actor_id: uuid.UUID | None,
    action: str,
    entity: str,
    entity_id: uuid.UUID | None = None,
    before: dict | None = None,
    after: dict | None = None,
    ip: str | None = None,
) -> AuditLog:
    """Adds an audit row to the session; the caller's commit saves it with the change."""
    row = AuditLog(
        actor_id=actor_id, action=action, entity=entity, entity_id=entity_id,
        before=before, after=after, ip=ip, created_by=actor_id,
    )
    db.add(row)
    return row
