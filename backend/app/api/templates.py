"""M5 business template library (+ admin template editor, FR-12.5)."""

import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import client_ip, get_current_user, require_roles
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams, paginate
from app.core.security import utcnow
from app.models import BusinessTemplate, User
from app.models.enums import Role, TemplateCategory
from app.schemas.common import Page
from app.schemas.template import TemplateCard, TemplateDetail, TemplateIn, TemplateUpdate
from app.services.audit import snapshot, write_audit
from app.services.calculations import total_capital_cost
from app.services.export import ExportFormat, export_response
from app.services.plans import template_monthly_profit
from app.services.settings import get_setting

router = APIRouter(tags=["templates"])
admin_router = APIRouter(prefix="/admin/templates", tags=["admin"])


_COMPUTED = {"typical_investment", "typical_monthly_profit"}


def _card(t: BusinessTemplate, calc_cfg: dict) -> TemplateCard:
    d = t.defaults or {}
    return TemplateCard.model_validate(
        {**{f: getattr(t, f) for f in TemplateCard.model_fields if f not in _COMPUTED},
         "typical_investment": total_capital_cost(d.get("capital_items", [])),
         "typical_monthly_profit": template_monthly_profit(d, calc_cfg)})


def _detail(t: BusinessTemplate, calc_cfg: dict) -> TemplateDetail:
    return TemplateDetail.model_validate({
        **_card(t, calc_cfg).model_dump(), "defaults": t.defaults, "licences": t.licences or [],
        "risks": t.risks or [], "market_tips_mr": t.market_tips_mr,
        "market_tips_en": t.market_tips_en})


def _query(category: TemplateCategory | None, include_inactive: bool = False):
    q = select(BusinessTemplate).where(BusinessTemplate.deleted_at.is_(None))
    if not include_inactive:
        q = q.where(BusinessTemplate.is_active.is_(True))
    if category:
        q = q.where(BusinessTemplate.category == category)
    return q.order_by(BusinessTemplate.name_en)


def _get(db: Session, template_id: uuid.UUID, include_inactive: bool = False) -> BusinessTemplate:
    t = db.get(BusinessTemplate, template_id)
    if not t or t.deleted_at or (not t.is_active and not include_inactive):
        raise not_found()
    return t


@router.get("/templates", response_model=Page[TemplateCard])
def list_templates(category: TemplateCategory | None = None, p: PageParams = Depends(),
                   _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-5.1/5.2: template cards, filter by category."""
    cfg = get_setting(db, "calc")
    rows, total = paginate(db, _query(category), p)
    return Page(items=[_card(r[0], cfg) for r in rows], total=total, page=p.page, size=p.size)


@router.get("/templates/export")
def export_templates(request: Request, format: ExportFormat = "csv",
                     category: TemplateCategory | None = None,
                     user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cfg = get_setting(db, "calc")
    rows = [_card(t, cfg).model_dump(mode="json") for t in db.scalars(_query(category))]
    return export_response(db, user, "templates", rows, format, client_ip(request))


@router.get("/templates/{template_id}", response_model=TemplateDetail)
def get_template(template_id: uuid.UUID, _: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return _detail(_get(db, template_id), get_setting(db, "calc"))


# ---- admin ----
_admin = require_roles(Role.ADMIN)


@admin_router.get("", response_model=Page[TemplateCard])
def admin_list(category: TemplateCategory | None = None, p: PageParams = Depends(),
               _: User = Depends(_admin), db: Session = Depends(get_db)):
    cfg = get_setting(db, "calc")
    rows, total = paginate(db, _query(category, include_inactive=True), p)
    return Page(items=[_card(r[0], cfg) for r in rows], total=total, page=p.page, size=p.size)


@admin_router.get("/{template_id}", response_model=TemplateDetail)
def admin_get(template_id: uuid.UUID, _: User = Depends(_admin), db: Session = Depends(get_db)):
    return _detail(_get(db, template_id, include_inactive=True), get_setting(db, "calc"))


@admin_router.post("", response_model=TemplateDetail, status_code=201)
def admin_create(body: TemplateIn, request: Request, user: User = Depends(_admin),
                 db: Session = Depends(get_db)):
    if db.scalar(select(BusinessTemplate).where(BusinessTemplate.code == body.code)):
        raise AppError("CODE_EXISTS", "A template with this code already exists.",
                       "हा कोड असलेला नमुना आधीच आहे.", 409)
    t = BusinessTemplate(**body.model_dump(mode="json"), created_by=user.id)
    db.add(t)
    db.flush()
    write_audit(db, actor_id=user.id, action="create", entity="business_template",
                entity_id=t.id, after=snapshot(t), ip=client_ip(request))
    db.commit()
    return _detail(t, get_setting(db, "calc"))


@admin_router.patch("/{template_id}", response_model=TemplateDetail)
def admin_update(template_id: uuid.UUID, body: TemplateUpdate, request: Request,
                 user: User = Depends(_admin), db: Session = Depends(get_db)):
    t = _get(db, template_id, include_inactive=True)
    before = snapshot(t)
    for k, v in body.model_dump(mode="json", exclude_unset=True).items():
        setattr(t, k, v)
    t.version += 1  # plans keep a copy of the values they started from
    write_audit(db, actor_id=user.id, action="update", entity="business_template",
                entity_id=t.id, before=before, after=snapshot(t), ip=client_ip(request))
    db.commit()
    return _detail(t, get_setting(db, "calc"))


@admin_router.delete("/{template_id}", status_code=204)
def admin_delete(template_id: uuid.UUID, request: Request, user: User = Depends(_admin),
                 db: Session = Depends(get_db)):
    t = _get(db, template_id, include_inactive=True)
    t.deleted_at = utcnow()
    write_audit(db, actor_id=user.id, action="delete", entity="business_template",
                entity_id=t.id, ip=client_ip(request))
    db.commit()
