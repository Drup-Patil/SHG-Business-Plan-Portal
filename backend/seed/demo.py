"""Demo story for the exhibition: plans in every status, comments, versions, schemes,
12 months of actuals (Lakhpati Didi and low-profit alerts), notifications and tickets.

Supa + Pandare carry the walk-through (CRP 9000000201, bank 9000000301, GP officer
9000000101, leaders 9000000401-404). Other GPs fill the dashboard. All data is fake.
Runs once (marker in the settings table); `python -m seed.run --reset-demo` rebuilds it.
"""

import random
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.plan_extras import _scheme_dict, scheme_context
from app.models import (
    ActualEntry,
    BankBranch,
    BusinessPlan,
    BusinessTemplate,
    GramPanchayat,
    Notification,
    PlanComment,
    PlanDocument,
    PlanMember,
    PlanScheme,
    PlanStatusEvent,
    PlanVersion,
    Scheme,
    Setting,
    Shg,
    ShgMember,
    SupportTicket,
    User,
)
from app.models.enums import MatchResult, Role, TicketStatus
from app.models.enums import PlanStatus as S
from app.schemas.plan import PlanData
from app.services.calculations import default_member_incomes
from app.services.pdf_text import STATUS
from app.services.plans import compute, initial_data, next_plan_no, store_results, sync_members
from app.services.schemes import apply_subsidy, match_scheme
from app.services.scope import user_scopes
from app.services.workflow import plan_people
from seed.shgs import SHG_WORDS

MARKER = "demo_data"
NOW = datetime.now(UTC)
TODAY = date.today()


def _ym(d: date, add: int) -> str:
    t = d.year * 12 + d.month - 1 + add
    return f"{t // 12:04d}-{t % 12 + 1:02d}"


# Path of statuses each final status walked through (returns shown where `ret`=True).
PATH = {
    S.DRAFT: [],
    S.SUBMITTED: [S.SUBMITTED],
    S.RETURNED: [S.SUBMITTED, S.RETURNED],
    S.CRP_APPROVED: [S.SUBMITTED, S.CRP_APPROVED],
    S.SENT_TO_BANK: [S.SUBMITTED, S.CRP_APPROVED, S.SENT_TO_BANK],
    S.BANK_REVIEW: [S.SUBMITTED, S.CRP_APPROVED, S.SENT_TO_BANK, S.BANK_REVIEW],
    S.BANK_QUERY: [S.SUBMITTED, S.CRP_APPROVED, S.SENT_TO_BANK, S.BANK_REVIEW, S.BANK_QUERY],
    S.SANCTIONED: [S.SUBMITTED, S.CRP_APPROVED, S.SENT_TO_BANK, S.BANK_REVIEW, S.SANCTIONED],
    S.REJECTED: [S.SUBMITTED, S.CRP_APPROVED, S.SENT_TO_BANK, S.BANK_REVIEW, S.REJECTED],
    S.DISBURSED: [
        S.SUBMITTED,
        S.CRP_APPROVED,
        S.SENT_TO_BANK,
        S.BANK_REVIEW,
        S.SANCTIONED,
        S.DISBURSED,
    ],
    S.ACTIVE: [
        S.SUBMITTED,
        S.CRP_APPROVED,
        S.SENT_TO_BANK,
        S.BANK_REVIEW,
        S.SANCTIONED,
        S.DISBURSED,
        S.ACTIVE,
    ],
}
BANK_SIDE = {S.BANK_REVIEW, S.BANK_QUERY, S.SANCTIONED, S.REJECTED, S.DISBURSED}
REMARKS = {
    S.RETURNED: "कच्च्या मालाचे दर पुन्हा तपासा आणि विक्री कुठे करणार ते लिहा.",
    S.BANK_QUERY: "Please attach machine quotation and confirm where the unit will run.",
    S.REJECTED: "Repayment capacity is too low for the loan asked. Reduce the loan and apply again.",
}

# (gp, shg index, template, final status, look, extra)
# look: green (template as is) / yellow (price 20% above market) / red (price below cost)
STORY = [
    ("SUPA", 0, "papad", S.DRAFT, "green", {}),
    ("SUPA", 0, "tailoring", S.RETURNED, "green", {"comments": True}),
    ("SUPA", 0, "dairy_2cows", S.ACTIVE, "green", {"months": 12, "lakhpati": True}),
    ("SUPA", 1, "masala", S.SUBMITTED, "yellow", {}),
    ("SUPA", 1, "tiffin", S.BANK_QUERY, "green", {"comments": True}),
    ("SUPA", 1, "mushroom", S.ACTIVE, "green", {"months": 9, "alert": True}),
    ("PAND", 0, "pickles", S.CRP_APPROVED, "green", {"scheme": "pmfme"}),
    ("PAND", 0, "goat_10_1", S.SENT_TO_BANK, "green", {}),
    ("PAND", 0, "incense", S.SANCTIONED, "green", {}),
    ("PAND", 1, "vermicompost", S.BANK_REVIEW, "green", {"second_version": True}),
    ("PAND", 1, "papad", S.DISBURSED, "green", {"scheme": "pmfme"}),
    ("PAND", 1, "tailoring", S.REJECTED, "red", {}),
    ("PAND", 1, "masala", S.CRP_APPROVED, "red", {}),
    ("SUPA", 2, "incense", S.DRAFT, "red", {}),
    ("SUPA", 3, "pickles", S.SUBMITTED, "green", {}),
]
FILL_TEMPLATES = [
    "papad",
    "masala",
    "pickles",
    "dairy_2cows",
    "goat_10_1",
    "tailoring",
    "incense",
    "vermicompost",
    "mushroom",
    "tiffin",
]
FILL_STATUS = [
    S.DRAFT,
    S.SUBMITTED,
    S.CRP_APPROVED,
    S.SANCTIONED,
    S.ACTIVE,
    S.ACTIVE,
    S.DISBURSED,
    S.REJECTED,
    S.BANK_REVIEW,
    S.RETURNED,
    S.ACTIVE,
    S.DRAFT,
]


def _users(db: Session) -> dict[str, User]:
    return {u.mobile: u for u in db.scalars(select(User).where(User.deleted_at.is_(None)))}


def _shg(db: Session, gp: GramPanchayat, gi: int, k: int) -> Shg:
    """The k-th SHG of a GP, named as seed/shgs.py names it (k 0/1 have leader logins)."""
    name = f"{SHG_WORDS[(gi * 2 + k) % 20]} महिला बचत गट" + (" - २" if k >= 2 else "")
    return db.scalar(select(Shg).where(Shg.gp_id == gp.id, Shg.name == name))


def _tune(db: Session, data: dict, look: str) -> dict:
    results, _ = compute(db, data)
    p = data["production"]
    if look == "yellow":
        p["selling_price"] = int(p["market_price"] * 1.2)
    elif look == "red":
        p["selling_price"] = int(results["cost_per_unit"] * 0.9)
    return data


def _event(db, plan, frm, to, actor, at, remark=None, amount=None):
    db.add(
        PlanStatusEvent(
            plan_id=plan.id,
            from_status=frm,
            to_status=to,
            actor_id=actor.id,
            remark=remark,
            sanctioned_amount=amount,
            event_at=at,
            created_by=actor.id,
        )
    )
    en, mr = STATUS[to.value]
    for uid in plan_people(db, plan, with_bank=to in BANK_SIDE | {S.SENT_TO_BANK}) - {actor.id}:
        db.add(
            Notification(
                user_id=uid,
                type="status",
                created_at=at,
                link=f"/plans/{plan.id}",
                title_en=f"{plan.plan_no} · {plan.title}: {en}",
                title_mr=f"{plan.plan_no} · {plan.title}: {mr}",
                read_at=at + timedelta(hours=3) if NOW - at > timedelta(days=4) else None,
            )
        )


def _make_plan(db, ctx, gp, shg, tpl, final, look, extra, created, leader, crp, bank):
    data = initial_data(db, tpl, None)
    members = list(
        db.scalars(
            select(ShgMember)
            .where(ShgMember.shg_id == shg.id, ShgMember.deleted_at.is_(None))
            .order_by(ShgMember.created_at)
        )
    )
    n = 2 if extra.get("lakhpati") else 3
    data["details"]["members"] = [
        {"shg_member_id": str(m.id), "role_in_business": "उत्पादन व विक्री", "monthly_wage": 0}
        for m in members[:n]
    ]
    data["details"]["place"] = shg.village
    months_back = extra.get("months", 0)
    data["details"]["start_month"] = (
        _ym(TODAY, -(months_back - 1)) if final == S.ACTIVE else _ym(created.date(), 2)
    )
    data = _tune(db, data, look)
    data = PlanData.model_validate(data).model_dump(mode="json")
    author = leader if leader and ctx["rng"].random() < 0.5 else crp
    plan = BusinessPlan(
        plan_no=next_plan_no(db, gp),
        shg_id=shg.id,
        template_id=tpl.id,
        title=data["details"]["title"],
        status=S.DRAFT,
        assigned_crp_id=shg.assigned_crp_id,
        created_by=author.id,
        created_at=created,
        updated_at=created,
    )
    db.add(plan)
    db.flush()
    v = PlanVersion(
        plan_id=plan.id,
        version_no=1,
        data=data,
        results={},
        viability_reasons=[],
        created_by=author.id,
        created_at=created,
    )
    db.add(v)
    db.flush()
    plan.current_version_id = v.id
    store_results(plan, v, *compute(db, data))
    sync_members(db, plan, data)
    db.add(
        PlanStatusEvent(
            plan_id=plan.id,
            to_status=S.DRAFT,
            actor_id=author.id,
            event_at=created,
            created_by=author.id,
        )
    )

    if code := extra.get("scheme"):
        scheme = db.scalar(select(Scheme).where(Scheme.code == code))
        results, _ = compute(db, data)
        m = match_scheme(_scheme_dict(scheme), scheme_context(db, plan, data, results))
        if m["result"] == "eligible" and m["subsidy_amount"]:
            data = {
                **data,
                "funding": apply_subsidy(
                    data["funding"], results["total_project_cost"], m["subsidy_amount"]
                ),
            }
            v.data = data
            store_results(plan, v, *compute(db, data))
            db.add(
                PlanScheme(
                    plan_id=plan.id,
                    scheme_id=scheme.id,
                    match_result=MatchResult.ELIGIBLE,
                    reasons=[],
                    applied=True,
                    subsidy_amount=m["subsidy_amount"],
                )
            )

    # walk the workflow, spacing the events out in time
    steps = PATH[final]
    at = created
    # running businesses: funded within ~6 weeks so the monthly figures follow
    span = timedelta(days=45) if final == S.ACTIVE else NOW - timedelta(days=2) - created
    gap = span / max(len(steps) + 1, 1)
    branch = ctx["branch_of"][gp.id]
    prev = S.DRAFT
    for to in steps:
        at = at + gap
        actor = bank if to in BANK_SIDE else (author if to == S.SUBMITTED else crp)
        remark, amount = REMARKS.get(to), None
        if to == S.SUBMITTED:
            v.locked, plan.submitted_at = True, at
        if to == S.SENT_TO_BANK:
            plan.bank_branch_id = branch.id
            if plan.viability == "red":
                remark = "गटाचा पूर्वीचा परतफेड इतिहास चांगला आहे; किंमत वाढवण्याचे ठरले आहे."
        if to == S.SANCTIONED:
            amount = data["funding"]["bank_loan"]["amount"]
            plan.sanctioned_amount, plan.sanctioned_on = amount, at.date()
        if to == S.DISBURSED:
            amount = plan.sanctioned_amount
            plan.disbursed_amount, plan.disbursed_on = amount, at.date()
        if to == S.ACTIVE:
            actor = author
        # vermicompost: returned once, edited (version 2), then resubmitted
        if extra.get("second_version") and to == S.CRP_APPROVED:
            _event(db, plan, prev, S.RETURNED, crp, at - gap / 2, REMARKS[S.RETURNED])
            v2data = {
                **v.data,
                "production": {
                    **v.data["production"],
                    "selling_price": int(v.data["production"]["selling_price"] * 1.05),
                },
            }
            v2 = PlanVersion(
                plan_id=plan.id,
                version_no=2,
                data=v2data,
                results={},
                viability_reasons=[],
                created_by=author.id,
                locked=True,
                created_at=at - gap / 3,
            )
            db.add(v2)
            db.flush()
            plan.current_version_id = v2.id
            store_results(plan, v2, *compute(db, v2data))
            v, data = v2, v2data
            _event(db, plan, S.RETURNED, S.SUBMITTED, author, at - gap / 4)
            prev = S.SUBMITTED
        _event(db, plan, prev, to, actor, at, remark, amount)
        prev = to
    plan.status = final
    plan.updated_at = at

    if extra.get("comments"):
        on = "returned" if final == S.RETURNED else "query"
        notes = (
            [
                ("funding", "स्वतःचा हिस्सा थोडा वाढवा, म्हणजे बँक कर्ज कमी होईल.", crp),
                ("market", "कोणत्या दुकानांना माल देणार ते नावासह लिहा.", crp),
            ]
            if on == "returned"
            else [
                ("capital", "Machine quotation is missing. Please add the supplier's quote.", bank),
                (None, "ठीक आहे, पुरवठादाराचे कोटेशन उद्या जोडतो.", leader or crp),
            ]
        )
        for k, (step, body, who) in enumerate(notes):
            db.add(
                PlanComment(
                    plan_id=plan.id,
                    version_id=v.id,
                    step_key=step,
                    author_id=who.id,
                    body=body,
                    resolved=False,
                    created_by=who.id,
                    created_at=at + timedelta(minutes=10 + k),
                )
            )
    if final in (S.ACTIVE,):
        _actuals(db, plan, v, author, extra, ctx["rng"])
    return plan


def _actuals(db, plan, v, author, extra, rng):
    months = {m["ym"]: m for m in v.results.get("months", [])}
    n = extra.get("months") or rng.randint(6, 12)
    members = [
        {"shg_member_id": m["shg_member_id"], "monthly_wage": m.get("monthly_wage", 0)}
        for m in v.data["details"]["members"]
    ]
    for i in range(n):
        ym = _ym(TODAY, -(n - 1) + i)
        p = months.get(ym)
        if not p:
            continue
        f = rng.uniform(0.9, 1.15)
        if extra.get("alert") and i >= n - 2:
            f = 0.55  # last two months well below plan
        revenue = int(p["revenue"] * f)
        expenses = int((p["running_cost"] + p["interest"]) * rng.uniform(0.95, 1.05))
        incomes = default_member_incomes(revenue, expenses, members)
        if extra.get("lakhpati"):
            incomes = {k: 9_000_00 for k in incomes}  # entered by hand: Rs 9,000 a month each
        db.add(
            ActualEntry(
                plan_id=plan.id,
                month=ym,
                units_produced=int(p["units"] * f),
                revenue=revenue,
                expenses=expenses,
                member_incomes=incomes,
                entered_by=author.id,
                created_by=author.id,
            )
        )


def _tickets(db: Session, u: dict[str, User], admin: User) -> None:
    rows = [
        (
            "9000000401",
            "PDF डाउनलोड होत नाही",
            "सारांश PDF वर क्लिक केल्यावर काहीच होत नाही.",
            60,
            None,
            TicketStatus.OPEN,
        ),
        (
            "9000000201",
            "नवीन बचत गट जोडायचा आहे",
            "मुरूम गावातील नवीन गट माझ्या यादीत दिसत नाही.",
            54,
            None,
            TicketStatus.OPEN,
        ),
        (
            "9000000301",
            "Branch name spelling",
            "Our branch name is shown wrongly on the plan PDF.",
            5,
            None,
            TicketStatus.OPEN,
        ),
        (
            "9000000402",
            "OTP उशिरा येतो",
            "OTP यायला २-३ मिनिटे लागतात.",
            30,
            "डेमो मोडमध्ये OTP 123456 आहे. प्रत्यक्ष SMS सेवा नंतर जोडली जाईल.",
            TicketStatus.IN_PROGRESS,
        ),
        (
            "9000000101",
            "Dashboard export",
            "CSV मध्ये मराठी अक्षरे दिसत नाहीत.",
            120,
            "Excel मध्ये Data → From Text निवडून UTF-8 वापरा. आता ठीक दिसेल.",
            TicketStatus.RESOLVED,
        ),
    ]
    for mobile, subject, body, hours_ago, reply, status in rows:
        who = u.get(mobile)
        if not who:
            continue
        created = NOW - timedelta(hours=hours_ago)
        t = SupportTicket(
            raised_by=who.id,
            subject=subject,
            body=body,
            status=status,
            created_at=created,
            created_by=who.id,
        )
        if reply:
            t.response, t.responded_by = reply, admin.id
            t.first_response_at = created + timedelta(hours=6)
            if status == TicketStatus.RESOLVED:
                t.resolved_at = created + timedelta(hours=8)
        db.add(t)


def seed_demo(db: Session, reset: bool = False) -> None:
    if db.scalar(select(Setting).where(Setting.key == MARKER)) and not reset:
        print("Demo data already present (use --reset-demo to rebuild).")
        return
    if reset:
        _clear(db)
    rng = random.Random(2027)
    u = _users(db)
    gps = {g.code: g for g in db.scalars(select(GramPanchayat))}
    branch_of = {}
    for b in db.scalars(select(BankBranch).where(BankBranch.deleted_at.is_(None))):
        for gid in b.gp_ids:
            branch_of[gid] = b
    bank_of_branch = {
        sc.scope_id: user
        for user in u.values()
        if user.role == Role.BANK_OFFICER
        for sc in user_scopes(db, user)
    }
    ctx = {"rng": rng, "branch_of": branch_of}
    gp_order = ["SUPA", "PAND", "MURM", "WANE", "MORG", "KATE", "PIMP", "KARA", "DORL", "GUNA"]
    leaders = {  # leaders 90000004NN: SHG 0 and 1 of each GP, in GP order
        (code, k): u.get(f"90000004{gi * 2 + k + 1:02d}")
        for gi, code in enumerate(gp_order)
        for k in range(2)
    }
    tpls = {t.code: t for t in db.scalars(select(BusinessTemplate))}

    def crp_for(shg):
        return db.get(User, shg.assigned_crp_id)

    for idx, (code, k, tcode, final, look, extra) in enumerate(STORY):
        gp = gps[code]
        shg = _shg(db, gp, gp_order.index(code), k)
        months = extra.get("months", 0)
        created = NOW - timedelta(days=max(30 * (months + 1), 20 + idx * 9))
        bank = bank_of_branch[branch_of[gp.id].id]
        _make_plan(
            db,
            ctx,
            gp,
            shg,
            tpls[tcode],
            final,
            look,
            extra,
            created,
            leaders.get((code, k)),
            crp_for(shg),
            bank,
        )

    n = 0
    for code in gp_order[2:]:
        gp = gps[code]
        for j in range(3):
            final = FILL_STATUS[n % len(FILL_STATUS)]
            tcode = FILL_TEMPLATES[(n * 3 + j) % len(FILL_TEMPLATES)]
            look = "green" if n % 4 else ("yellow" if n % 8 else "red")
            if final in (S.ACTIVE, S.DISBURSED, S.SANCTIONED) and look == "red":
                look = "green"
            extra = {}
            if final == S.ACTIVE:
                extra = {"months": rng.randint(6, 12)}
                if n % 5 == 0:
                    extra["lakhpati"] = True
                elif n % 7 == 0:
                    extra["alert"] = True
            shg = _shg(db, gp, gp_order.index(code), j)
            created = NOW - timedelta(days=30 * (extra.get("months", 0) + 1) + rng.randint(0, 120))
            bank = bank_of_branch[branch_of[gp.id].id]
            _make_plan(
                db,
                ctx,
                gp,
                shg,
                tpls[tcode],
                final,
                look,
                extra,
                created,
                leaders.get((code, j)),
                crp_for(shg),
                bank,
            )
            n += 1

    _tickets(db, u, u["9000000001"])
    marker = db.scalar(select(Setting).where(Setting.key == MARKER))
    if marker is None:
        db.add(Setting(key=MARKER, value={"version": 1}, description="Demo data loaded"))
    print("Demo data loaded.")


def _clear(db: Session) -> None:
    """--reset-demo only: removes all plans and their actuals, comments, notifications and
    tickets, so the demo starts clean."""
    for model in (ActualEntry, PlanComment, PlanScheme, PlanStatusEvent, PlanDocument, PlanMember):
        db.execute(model.__table__.delete())
    db.execute(update(BusinessPlan).values(current_version_id=None))
    db.execute(PlanVersion.__table__.delete())
    db.execute(BusinessPlan.__table__.delete())
    db.execute(Notification.__table__.delete())
    db.execute(SupportTicket.__table__.delete())
    db.flush()
