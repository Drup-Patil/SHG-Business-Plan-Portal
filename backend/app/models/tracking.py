import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CommonMixin
from app.models.enums import TicketStatus, pg_enum


class ActualEntry(CommonMixin, Base):
    __tablename__ = "actual_entry"
    __table_args__ = (UniqueConstraint("plan_id", "month"),)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("business_plan.id"), index=True)
    month: Mapped[str] = mapped_column(String(7))  # YYYY-MM
    units_produced: Mapped[int] = mapped_column(Integer, default=0)
    revenue: Mapped[int] = mapped_column(BigInteger, default=0)  # paise
    expenses: Mapped[int] = mapped_column(BigInteger, default=0)  # paise
    member_incomes: Mapped[dict] = mapped_column(JSONB, default=dict)  # {shg_member_id: paise}
    entered_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))


class Notification(CommonMixin, Base):
    __tablename__ = "notification"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"), index=True)
    type: Mapped[str] = mapped_column(String(40))
    title_mr: Mapped[str] = mapped_column(String(300))
    title_en: Mapped[str] = mapped_column(String(300))
    link: Mapped[str | None] = mapped_column(String(300))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SupportTicket(CommonMixin, Base):
    __tablename__ = "support_ticket"
    raised_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"))
    gp_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("gram_panchayat.id"))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[TicketStatus] = mapped_column(
        pg_enum(TicketStatus, "ticket_status"), default=TicketStatus.OPEN
    )
    first_response_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    response: Mapped[str | None] = mapped_column(Text)  # admin's reply
    responded_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLog(CommonMixin, Base):
    __tablename__ = "audit_log"
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    action: Mapped[str] = mapped_column(String(40), index=True)  # login/create/update/delete/export
    entity: Mapped[str] = mapped_column(String(60), index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    before: Mapped[dict | None] = mapped_column(JSONB)
    after: Mapped[dict | None] = mapped_column(JSONB)
    ip: Mapped[str | None] = mapped_column(String(45))
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class Setting(CommonMixin, Base):
    __tablename__ = "setting"
    key: Mapped[str] = mapped_column(String(100), unique=True)
    value: Mapped[dict] = mapped_column(JSONB)
    description: Mapped[str | None] = mapped_column(Text)
