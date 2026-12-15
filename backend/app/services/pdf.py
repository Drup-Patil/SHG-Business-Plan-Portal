"""Business plan PDF (M9): Jinja2 HTML + WeasyPrint, Noto Sans Devanagari.

build_context() gathers everything the templates need; render_pdf() turns it into bytes.
One template serves both languages; labels come from pdf_text."""

import os
import uuid
from datetime import date, datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.i18n import format_inr
from app.models import BusinessPlan, GramPanchayat, PlanVersion, Shg, ShgMember
from app.models.catalog import Scheme
from app.models.enums import PlanStatus
from app.models.plan import PlanScheme
from app.services import pdf_text as tx
from app.services.pdf_charts import donut, legend, profit_bars
from app.services.plans import compute

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
# FR-9.5: 'DRAFT' watermark until the CRP approves the plan.
DRAFT_STATUSES = {PlanStatus.DRAFT, PlanStatus.SUBMITTED, PlanStatus.RETURNED}

_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR), autoescape=select_autoescape(["html", "j2"])
)
_env.filters["inr"] = format_inr
_env.filters["pct"] = lambda v: f"{round(float(v) * 100):d}%"


def _loc(obj: dict, field: str, lang: str) -> str:
    return obj.get(f"{field}_{lang}") or obj.get(f"{field}_mr") or obj.get(f"{field}_en") or ""


def build_context(db: Session, plan: BusinessPlan, lang: str) -> dict:
    version = db.get(PlanVersion, plan.current_version_id)
    data = version.data
    results, viability = compute(db, data)  # fresh figures from the stored inputs
    shg = db.get(Shg, plan.shg_id)
    gp = db.get(GramPanchayat, shg.gp_id)
    member_ids = [m["shg_member_id"] for m in data["details"]["members"]]
    members_by_id = (
        {
            str(m.id): m
            for m in db.scalars(
                select(ShgMember).where(ShgMember.id.in_([uuid.UUID(i) for i in member_ids]))
            ).all()
        }
        if member_ids
        else {}
    )
    promoters = [
        {
            "name": members_by_id[m["shg_member_id"]].name,
            "role": tx.pick(tx.ROLE_IN_SHG, members_by_id[m["shg_member_id"]].role_in_shg, lang),
            "work": m.get("role_in_business") or "—",
            "wage": m.get("monthly_wage", 0),
        }
        for m in data["details"]["members"]
        if m["shg_member_id"] in members_by_id
    ]
    office = db.scalars(
        select(ShgMember).where(
            ShgMember.shg_id == shg.id,
            ShgMember.deleted_at.is_(None),
            ShgMember.role_in_shg.in_(["president", "secretary", "treasurer"]),
        )
    ).all()
    member_count = (
        db.query(ShgMember)
        .filter(ShgMember.shg_id == shg.id, ShgMember.deleted_at.is_(None))
        .count()
    )

    applied = db.execute(
        select(PlanScheme, Scheme)
        .join(Scheme, Scheme.id == PlanScheme.scheme_id)
        .where(PlanScheme.plan_id == plan.id, PlanScheme.applied.is_(True))
    ).first()
    scheme = applied[1] if applied else None
    docs = [d[1 if lang == "mr" else 0] for d in tx.GENERIC_DOCS]
    if scheme:
        docs += [
            _loc(d, "name", lang) for d in scheme.documents if _loc(d, "name", lang) not in docs
        ]

    prod, run = data["production"], data["running"]
    unit = _loc(prod, "unit", lang)
    kinds = results["capital_by_kind"]
    parts = [(tx.pick(tx.KIND, k, lang), v) for k, v in kinds.items()] + [
        (tx.T["wc"][1 if lang == "mr" else 0], results["working_capital"])
    ]
    months = results["months"]
    L = tx.labels(lang)
    return {
        "lang": lang,
        "L": L,
        "plan": plan,
        "version": version,
        "data": data,
        "r": results,
        "status_label": tx.pick(tx.STATUS, plan.status, lang),
        "draft": plan.status in DRAFT_STATUSES,
        "viability": viability,
        "viability_label": tx.pick(tx.VIABILITY, viability["level"], lang),
        "msg": "message_mr" if lang == "mr" else "message_en",
        "shg": shg,
        "gp_name": gp.name_mr if lang == "mr" else gp.name_en,
        "member_count": member_count,
        "promoters": promoters,
        "office": [
            {"name": m.name, "role": tx.pick(tx.ROLE_IN_SHG, m.role_in_shg, lang)} for m in office
        ],
        "repayment_label": tx.pick(tx.REPAYMENT, shg.repayment_status, lang),
        "applicant_label": tx.pick(
            tx.APPLICANT, data["details"].get("applicant_type", "shg"), lang
        ),
        "unit_status_label": tx.pick(tx.UNIT, data["details"].get("unit_status", "new"), lang),
        "unit": unit,
        "capital": [
            {
                "name": _loc(i, "name", lang),
                "kind": tx.pick(tx.KIND, i["kind"], lang),
                "qty": i["qty"],
                "rate": i["rate"],
                "amount": round(i["qty"] * i["rate"]),
            }
            for i in data["capital"]["items"]
        ],
        "raw": [
            {
                "name": _loc(m, "name", lang),
                "unit": _loc(m, "unit", lang),
                "qty": m["qty_per_unit"],
                "rate": m["rate"],
                "amount": round(m["qty_per_unit"] * m["rate"]),
            }
            for m in run["raw_materials"]
        ],
        "fixed": [
            {"name": _loc(f, "name", lang), "monthly": f["monthly"]} for f in run["fixed_costs"]
        ],
        "buyers": [tx.pick(tx.BUYERS, b, lang) for b in data.get("market", {}).get("buyers", [])],
        "market": data.get("market", {}),
        "risks": [
            {
                "risk": _loc(x, "risk", lang),
                "solution": _loc(x, "solution", lang),
                "checked": x.get("checked"),
            }
            for x in data.get("risks", {}).get("items", [])
        ],
        "licences": [
            {
                "name": _loc(x, "name", lang),
                "authority": x.get("authority") or "—",
                "cost": x.get("cost", 0),
                "status": L[f"lic_{x.get('status', 'needed')}"],
            }
            for x in data.get("licences", {}).get("items", [])
        ],
        "scheme": scheme,
        "scheme_name": (scheme.name_mr if lang == "mr" else scheme.name_en) if scheme else None,
        "documents": docs,
        "chart_cost": donut(parts),
        "cost_legend": legend(parts),
        "chart_profit": profit_bars([m["net_profit"] for m in months], [m["ym"] for m in months]),
        "breakeven_pct": (
            round(100 * results["breakeven_units_per_month"] / results["units_per_month_y1"])
            if results.get("breakeven_units_per_month") and results["units_per_month_y1"]
            else None
        ),
        "today": date.today().strftime("%d/%m/%Y"),
        "font": "Noto Sans Devanagari",
    }


def render_pdf(ctx: dict, kind: str) -> bytes:
    from weasyprint import HTML  # heavy import: only when a PDF is generated

    html = _env.get_template(
        "plan_summary.html.j2" if kind == "summary" else "plan_full.html.j2"
    ).render(**ctx)
    return HTML(string=html, base_url=str(TEMPLATE_DIR)).write_pdf()


def store_pdf(plan: BusinessPlan, version: PlanVersion, lang: str, kind: str, pdf: bytes) -> str:
    folder = Path(get_settings().storage_dir) / "plans" / str(plan.id)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    path = folder / f"{plan.plan_no}_v{version.version_no}_{lang}_{kind}_{stamp}.pdf"
    path.write_bytes(pdf)
    os.chmod(path, 0o640)
    return str(path)
