"""M10 review and bank workflow (FR-10.1-10.7).

The transition table is pure data; `allowed_actions` and `check_action` are pure functions.
`apply_action` changes the plan, writes the status event, notifications and audit row.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError, forbidden
from app.models import (
    BankBranch,
    BusinessPlan,
    Notification,
    PlanStatusEvent,
    PlanVersion,
    Shg,
    User,
    UserScope,
)
from app.models.enums import PlanStatus as S
from app.models.enums import Role, ScopeType, Viability
from app.services.audit import write_audit
from app.services.pdf_text import STATUS
from app.services.plans import can_edit_plan

# Who may act: "builder" = SHG leader of the SHG or its CRP; "crp" = the SHG's CRP;
# "bank" = bank officer of the branch the plan was sent to.
BUILDER, CRP, BANK = "builder", "crp", "bank"
BANK_STAGES = {S.SENT_TO_BANK, S.BANK_REVIEW, S.BANK_QUERY, S.SANCTIONED, S.REJECTED, S.DISBURSED}


@dataclass(frozen=True)
class Action:
    to: S
    sources: frozenset
    actor: str
    needs: frozenset = field(default_factory=frozenset)  # remark / branch / amount / on_date


ACTIONS: dict[str, Action] = {
    "submit": Action(S.SUBMITTED, frozenset({S.DRAFT, S.RETURNED}), BUILDER),
    "return": Action(S.RETURNED, frozenset({S.SUBMITTED}), CRP, frozenset({"remark"})),
    "approve": Action(S.CRP_APPROVED, frozenset({S.SUBMITTED}), CRP),
    "send_to_bank": Action(S.SENT_TO_BANK, frozenset({S.CRP_APPROVED}), CRP, frozenset({"branch"})),
    "start_review": Action(S.BANK_REVIEW, frozenset({S.SENT_TO_BANK}), BANK),
    "raise_query": Action(
        S.BANK_QUERY, frozenset({S.SENT_TO_BANK, S.BANK_REVIEW}), BANK, frozenset({"remark"})
    ),
    "answer_query": Action(
        S.BANK_REVIEW, frozenset({S.BANK_QUERY}), BUILDER, frozenset({"remark"})
    ),
    "sanction": Action(
        S.SANCTIONED,
        frozenset({S.SENT_TO_BANK, S.BANK_REVIEW}),
        BANK,
        frozenset({"amount", "on_date"}),
    ),
    "reject": Action(
        S.REJECTED, frozenset({S.SENT_TO_BANK, S.BANK_REVIEW}), BANK, frozenset({"remark"})
    ),
    "disburse": Action(
        S.DISBURSED, frozenset({S.SANCTIONED}), BANK, frozenset({"amount", "on_date"})
    ),
}


def allowed_actions(status: S, roles: set[str]) -> list[str]:
    """Actions open to someone holding `roles` while the plan is in `status` (pure)."""
    return [k for k, a in ACTIONS.items() if status in a.sources and a.actor in roles]


def missing_fields(action: str, payload: dict) -> list[str]:
    """Required inputs the payload lacks (pure)."""
    out = []
    for f in sorted(ACTIONS[action].needs):
        v = payload.get(f)
        if v is None or (isinstance(v, str) and not v.strip()) or (f == "amount" and v <= 0):
            out.append(f)
    return out


def actor_roles(db: Session, user: User, plan: BusinessPlan) -> set[str]:
    roles: set[str] = set()
    if can_edit_plan(db, user, plan):
        roles.add(BUILDER)
        if user.role == Role.CRP:
            roles.add(CRP)
    if (
        user.role == Role.BANK_OFFICER
        and plan.bank_branch_id
        and any(
            s.scope_type == ScopeType.BRANCH and s.scope_id == plan.bank_branch_id
            for s in db.scalars(
                select(UserScope).where(
                    UserScope.user_id == user.id, UserScope.deleted_at.is_(None)
                )
            )
        )
    ):
        roles.add(BANK)
    return roles


def _err(code: str, en: str, mr: str, status: int = 409) -> AppError:
    return AppError(code, en, mr, status)


def apply_action(
    db: Session, user: User, plan: BusinessPlan, action: str, payload: dict, ip: str | None
) -> PlanStatusEvent:
    a = ACTIONS.get(action)
    if a is None:
        raise _err("ACTION_UNKNOWN", "Unknown action.", "अज्ञात कृती.", 404)
    roles = actor_roles(db, user, plan)
    if a.actor not in roles:
        raise forbidden()
    if plan.status not in a.sources:
        raise _err(
            "STATUS_CHANGED",
            "This plan's status has changed. Please reload.",
            "आराखड्याची स्थिती बदलली आहे. कृपया पुन्हा उघडा.",
        )
    if missing := missing_fields(action, payload):
        raise AppError(
            "FIELDS_REQUIRED",
            "Please fill: " + ", ".join(missing),
            "कृपया भरा: " + ", ".join(missing),
            422,
        )
    version = db.get(PlanVersion, plan.current_version_id)
    before = {"status": plan.status.value}

    if action == "submit":
        gap = (version.results or {}).get("funding_gap")
        if gap is None:
            raise _err("PLAN_INCOMPLETE", "Please complete the plan first.", "आधी आराखडा पूर्ण करा.")
        if gap != 0:
            raise _err(
                "FUNDING_GAP",
                "Money needed and money arranged do not match. Fix step 6 first.",
                "लागणारे पैसे आणि जमवलेले पैसे जुळत नाहीत. आधी पायरी ६ दुरुस्त करा.",
            )
        version.locked = True
        plan.submitted_at = datetime.now(UTC)
    elif action == "answer_query":
        version.locked = True
    elif action == "send_to_bank":
        # BRD: Red plans go to a bank only with a CRP override reason.
        if plan.viability == Viability.RED and not (payload.get("remark") or "").strip():
            raise AppError(
                "RED_NEEDS_REASON",
                "This plan is rated Red. Write why it should still go to the bank.",
                "हा आराखडा लाल आहे. तरीही बँकेकडे का पाठवायचा ते कारण लिहा.",
                422,
            )
        branch = db.get(BankBranch, payload["branch"])
        if branch is None or branch.deleted_at is not None:
            raise _err("BRANCH_NOT_FOUND", "Bank branch not found.", "बँक शाखा सापडली नाही.", 404)
        plan.bank_branch_id = branch.id
    elif action == "sanction":
        plan.sanctioned_amount, plan.sanctioned_on = payload["amount"], payload["on_date"]
    elif action == "disburse":
        plan.disbursed_amount, plan.disbursed_on = payload["amount"], payload["on_date"]

    event = PlanStatusEvent(
        plan_id=plan.id,
        from_status=plan.status,
        to_status=a.to,
        actor_id=user.id,
        remark=(payload.get("remark") or "").strip() or None,
        sanctioned_amount=payload.get("amount") if action in ("sanction", "disburse") else None,
        created_by=user.id,
    )
    db.add(event)
    plan.status = a.to
    notify_status(db, plan, a.to, actor_id=user.id)
    write_audit(
        db,
        actor_id=user.id,
        action="status",
        entity="business_plan",
        entity_id=plan.id,
        before=before,
        after={"status": a.to.value, "action": action, **_jsonable(payload)},
        ip=ip,
    )
    return event


def _jsonable(d: dict) -> dict:
    return {
        k: (v.isoformat() if isinstance(v, date) else str(v) if isinstance(v, uuid.UUID) else v)
        for k, v in d.items()
        if v is not None
    }


# ---------- notifications (FR-10.7, in-app only) ----------
def plan_people(db: Session, plan: BusinessPlan, with_bank: bool) -> set[uuid.UUID]:
    """SHG leaders of the SHG, its CRP, and (optionally) officers of the plan's branch."""
    ids: set[uuid.UUID] = set()
    shg = db.get(Shg, plan.shg_id)
    for crp in (plan.assigned_crp_id, shg.assigned_crp_id if shg else None):
        if crp:
            ids.add(crp)
    scopes = [(ScopeType.SHG, plan.shg_id, Role.SHG_LEADER)]
    if with_bank and plan.bank_branch_id:
        scopes.append((ScopeType.BRANCH, plan.bank_branch_id, Role.BANK_OFFICER))
    for st, sid, role in scopes:
        ids |= set(
            db.scalars(
                select(User.id)
                .join(UserScope, UserScope.user_id == User.id)
                .where(
                    UserScope.scope_type == st,
                    UserScope.scope_id == sid,
                    UserScope.deleted_at.is_(None),
                    User.role == role,
                    User.is_active.is_(True),
                    User.deleted_at.is_(None),
                )
            )
        )
    return ids


def notify(db: Session, user_ids: set[uuid.UUID], type_: str, en: str, mr: str, link: str) -> None:
    for uid in user_ids:
        db.add(
            Notification(user_id=uid, type=type_, title_en=en[:300], title_mr=mr[:300], link=link)
        )


def notify_status(db: Session, plan: BusinessPlan, to: S, actor_id: uuid.UUID) -> None:
    en, mr = STATUS[to.value]
    people = plan_people(db, plan, with_bank=to in BANK_STAGES) - {actor_id}
    notify(
        db,
        people,
        "status",
        f"{plan.plan_no} · {plan.title}: {en}",
        f"{plan.plan_no} · {plan.title}: {mr}",
        f"/plans/{plan.id}",
    )


def notify_comment(db: Session, plan: BusinessPlan, actor_id: uuid.UUID) -> None:
    people = plan_people(db, plan, with_bank=plan.status in BANK_STAGES) - {actor_id}
    notify(
        db,
        people,
        "comment",
        f"{plan.plan_no} · {plan.title}: new comment",
        f"{plan.plan_no} · {plan.title}: नवीन टिप्पणी",
        f"/plans/{plan.id}#comments",
    )
