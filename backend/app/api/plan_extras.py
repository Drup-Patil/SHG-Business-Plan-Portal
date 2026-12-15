"""M8 scheme matching and M9 plan PDF, under /plans/{id}."""

import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.plans import _out
from app.core.db import get_db
from app.core.deps import client_ip, get_current_user, require_roles
from app.core.errors import AppError, not_found
from app.models import BusinessPlan, BusinessTemplate, PlanVersion, Shg, User
from app.models.catalog import Scheme
from app.models.enums import MatchResult, Role
from app.models.plan import PlanDocument, PlanScheme
from app.schemas.plan import PlanData, PlanOut, SchemeMatchOut
from app.services import scheme_text
from app.services.audit import write_audit
from app.services.pdf import build_context, render_pdf, store_pdf
from app.services.plans import (
    compute,
    editable_version,
    ensure_editable,
    get_visible_plan,
    store_results,
)
from app.services.schemes import ELIGIBLE, apply_subsidy, match_scheme

router = APIRouter(prefix="/plans", tags=["plans"])
_builders = require_roles(Role.SHG_LEADER, Role.CRP)


def _months_since(d: date | None) -> int | None:
    if d is None:
        return None
    t = date.today()
    return (t.year - d.year) * 12 + t.month - d.month - (1 if t.day < d.day else 0)


def scheme_context(db: Session, plan: BusinessPlan, data: dict, results: dict) -> dict:
    shg = db.get(Shg, plan.shg_id)
    tpl = db.get(BusinessTemplate, plan.template_id) if plan.template_id else None
    f = data["funding"]
    return {
        "category": tpl.category if tpl else None,
        "project_cost": results["total_project_cost"],
        "capital_cost": results["total_capital_cost"],
        "bank_loan": f["bank_loan"]["amount"],
        "shg_loan": f["shg_loan"]["amount"],
        "own_contribution": f["own_contribution"],
        "applicant_type": data["details"].get("applicant_type", "shg"),
        "unit_status": data["details"].get("unit_status", "new"),
        "shg_age_months": _months_since(shg.formation_date),
        "repayment_status": shg.repayment_status,
    }


def _scheme_dict(s: Scheme) -> dict:
    return {
        "rules": s.rules,
        "subsidy_pct": s.subsidy_pct,
        "subsidy_cap": s.subsidy_cap,
        "own_contribution_pct": s.own_contribution_pct,
    }


def _matches(db: Session, plan: BusinessPlan) -> list[tuple[Scheme, dict]]:
    data = db.get(PlanVersion, plan.current_version_id).data
    results, _ = compute(db, data)
    ctx = scheme_context(db, plan, data, results)
    schemes = db.scalars(
        select(Scheme)
        .where(Scheme.is_active.is_(True), Scheme.deleted_at.is_(None))
        .order_by(Scheme.code)
    ).all()
    return [(s, match_scheme(_scheme_dict(s), ctx)) for s in schemes]


@router.get("/{plan_id}/schemes", response_model=list[SchemeMatchOut])
def plan_schemes(
    plan_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """FR-8.2/8.3: every active scheme: eligible / maybe / not eligible, reasons, documents."""
    plan = get_visible_plan(db, user, plan_id)
    applied = set(
        db.scalars(
            select(PlanScheme.scheme_id).where(
                PlanScheme.plan_id == plan.id, PlanScheme.applied.is_(True)
            )
        ).all()
    )
    order = {"eligible": 0, "maybe": 1, "not_eligible": 2}
    out = [
        SchemeMatchOut(
            scheme_id=s.id,
            code=s.code,
            name_mr=s.name_mr,
            name_en=s.name_en,
            description_mr=s.description_mr,
            description_en=s.description_en,
            official_url=s.official_url,
            result=m["result"],
            reasons=scheme_text.with_text(m["reasons"]),
            notes=scheme_text.with_text(m["notes"]),
            subsidy_amount=m["subsidy_amount"],
            documents=s.documents,
            applied=s.id in applied,
        )
        for s, m in _matches(db, plan)
    ]
    return sorted(out, key=lambda x: (not x.applied, order[x.result]))


def _set_subsidy(
    db: Session,
    plan: BusinessPlan,
    user: User,
    scheme: Scheme | None,
    amount: int,
    match: dict | None,
    request: Request,
) -> PlanOut:
    version = editable_version(db, plan, user)
    data = dict(version.data)
    before = data["funding"]
    cost = compute(db, data)[0]["total_project_cost"]
    data["funding"] = apply_subsidy(before, cost, amount)
    data = PlanData.model_validate(data).model_dump(mode="json")
    version.data = data
    store_results(plan, version, *compute(db, data))
    for ps in db.scalars(select(PlanScheme).where(PlanScheme.plan_id == plan.id)).all():
        ps.applied = False
    if scheme:
        ps = db.scalar(
            select(PlanScheme).where(
                PlanScheme.plan_id == plan.id, PlanScheme.scheme_id == scheme.id
            )
        )
        if not ps:
            ps = PlanScheme(
                plan_id=plan.id,
                scheme_id=scheme.id,
                match_result=MatchResult(match["result"]),
                created_by=user.id,
            )
            db.add(ps)
        ps.match_result, ps.reasons = MatchResult(match["result"]), match["reasons"]
        ps.applied, ps.subsidy_amount = True, amount
    write_audit(
        db,
        actor_id=user.id,
        action="update",
        entity="plan_version",
        entity_id=version.id,
        before={"funding": before},
        after={"funding": data["funding"], "scheme": scheme.code if scheme else None},
        ip=client_ip(request),
    )
    db.commit()
    return _out(db, user, plan.id)


@router.post("/{plan_id}/schemes/{scheme_id}/apply", response_model=PlanOut)
def apply_scheme(
    plan_id: uuid.UUID,
    scheme_id: uuid.UUID,
    request: Request,
    user: User = Depends(_builders),
    db: Session = Depends(get_db),
):
    """FR-8.4: put the scheme's subsidy into the funding plan (one scheme at a time)."""
    plan = get_visible_plan(db, user, plan_id)
    ensure_editable(db, user, plan)
    match = next((m for s, m in _matches(db, plan) if s.id == scheme_id), None)
    scheme = db.get(Scheme, scheme_id)
    if match is None or scheme is None:
        raise not_found()
    if match["result"] != ELIGIBLE:
        raise AppError(
            "SCHEME_NOT_ELIGIBLE",
            "This plan is not eligible for the scheme yet.",
            "हा आराखडा अजून या योजनेसाठी पात्र नाही.",
            409,
        )
    return _set_subsidy(db, plan, user, scheme, match["subsidy_amount"], match, request)


@router.delete("/{plan_id}/schemes/apply", response_model=PlanOut)
def remove_scheme(
    plan_id: uuid.UUID,
    request: Request,
    user: User = Depends(_builders),
    db: Session = Depends(get_db),
):
    """Remove the applied subsidy; the bank loan covers the amount again."""
    plan = get_visible_plan(db, user, plan_id)
    ensure_editable(db, user, plan)
    return _set_subsidy(db, plan, user, None, 0, None, request)


@router.get("/{plan_id}/pdf")
def plan_pdf(
    plan_id: uuid.UUID,
    request: Request,
    lang: Literal["mr", "en"] = "mr",
    kind: Literal["full", "summary"] = Query("full"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-9.1/9.4: full bank-ready plan or one-page member summary of the current version."""
    plan = get_visible_plan(db, user, plan_id)
    version = db.get(PlanVersion, plan.current_version_id)
    pdf = render_pdf(build_context(db, plan, lang), kind)
    path = store_pdf(plan, version, lang, kind, pdf)
    doc = PlanDocument(
        plan_id=plan.id,
        version_id=version.id,
        language=lang,
        kind=kind,
        file_path=path,
        created_by=user.id,
    )
    db.add(doc)
    db.flush()
    write_audit(
        db,
        actor_id=user.id,
        action="export",
        entity="plan_document",
        entity_id=doc.id,
        after={"plan_no": plan.plan_no, "version": version.version_no, "lang": lang, "kind": kind},
        ip=client_ip(request),
    )
    db.commit()
    name = (
        f"{plan.plan_no}_v{version.version_no}_{lang}{'_summary' if kind == 'summary' else ''}.pdf"
    )
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
