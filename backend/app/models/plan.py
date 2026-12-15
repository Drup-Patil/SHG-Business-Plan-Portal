import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CommonMixin
from app.models.enums import Language, MatchResult, PlanStatus, Viability, pg_enum


class BusinessPlan(CommonMixin, Base):
    __tablename__ = "business_plan"
    plan_no: Mapped[str] = mapped_column(String(40), unique=True)  # BRM-SUPA-2026-0012
    shg_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shg.id"), index=True)
    template_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("business_template.id"))
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[PlanStatus] = mapped_column(
        pg_enum(PlanStatus, "plan_status"), default=PlanStatus.DRAFT, index=True
    )
    current_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("plan_version.id", use_alter=True)
    )
    viability: Mapped[Viability | None] = mapped_column(pg_enum(Viability, "viability"), index=True)
    assigned_crp_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"), index=True)
    bank_branch_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("bank_branch.id"), index=True
    )
    # Key figures copied from the current version for dashboards (paise).
    total_project_cost: Mapped[int | None] = mapped_column(BigInteger)
    avg_monthly_profit: Mapped[int | None] = mapped_column(BigInteger)
    loan_amount: Mapped[int | None] = mapped_column(BigInteger)
    sanctioned_amount: Mapped[int | None] = mapped_column(BigInteger)
    sanctioned_on: Mapped[date | None] = mapped_column(Date)
    disbursed_amount: Mapped[int | None] = mapped_column(BigInteger)
    disbursed_on: Mapped[date | None] = mapped_column(Date)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PlanVersion(CommonMixin, Base):
    __tablename__ = "plan_version"
    __table_args__ = (UniqueConstraint("plan_id", "version_no"),)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_plan.id"), index=True)
    version_no: Mapped[int] = mapped_column(Integer)
    data: Mapped[dict] = mapped_column(JSONB, default=dict)  # all wizard inputs
    results: Mapped[dict] = mapped_column(JSONB, default=dict)  # computed figures + projection
    viability_reasons: Mapped[list] = mapped_column(JSONB, default=list)
    locked: Mapped[bool] = mapped_column(Boolean, default=False)


class PlanMember(CommonMixin, Base):
    __tablename__ = "plan_member"
    __table_args__ = (UniqueConstraint("plan_id", "shg_member_id"),)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_plan.id"), index=True)
    shg_member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shg_member.id"))
    role_in_business: Mapped[str | None] = mapped_column(String(100))
    monthly_wage: Mapped[int] = mapped_column(BigInteger, default=0)  # paise


class PlanScheme(CommonMixin, Base):
    __tablename__ = "plan_scheme"
    __table_args__ = (UniqueConstraint("plan_id", "scheme_id"),)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_plan.id"), index=True)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scheme.id"))
    match_result: Mapped[MatchResult] = mapped_column(pg_enum(MatchResult, "match_result"))
    reasons: Mapped[list] = mapped_column(JSONB, default=list)
    applied: Mapped[bool] = mapped_column(Boolean, default=False)
    subsidy_amount: Mapped[int] = mapped_column(BigInteger, default=0)  # paise


class PlanStatusEvent(CommonMixin, Base):
    __tablename__ = "plan_status_event"
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_plan.id"), index=True)
    from_status: Mapped[PlanStatus | None] = mapped_column(pg_enum(PlanStatus, "from_status"))
    to_status: Mapped[PlanStatus] = mapped_column(pg_enum(PlanStatus, "to_status"))
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    remark: Mapped[str | None] = mapped_column(Text)
    sanctioned_amount: Mapped[int | None] = mapped_column(BigInteger)  # paise
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlanComment(CommonMixin, Base):
    __tablename__ = "plan_comment"
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_plan.id"), index=True)
    version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("plan_version.id"))
    step_key: Mapped[str | None] = mapped_column(String(40))
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    body: Mapped[str] = mapped_column(Text)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)


class PlanDocument(CommonMixin, Base):
    __tablename__ = "plan_document"
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_plan.id"), index=True)
    version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("plan_version.id"))
    language: Mapped[Language] = mapped_column(pg_enum(Language, "language"))
    kind: Mapped[str] = mapped_column(String(20), default="full")  # full / summary (FR-9.4)
    file_path: Mapped[str] = mapped_column(String(300))
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
