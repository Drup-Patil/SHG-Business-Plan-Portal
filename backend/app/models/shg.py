import uuid
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedString
from app.models.base import Base, CommonMixin


class Shg(CommonMixin, Base):
    __tablename__ = "shg"
    gp_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gram_panchayat.id"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    village: Mapped[str] = mapped_column(String(150))
    formation_date: Mapped[date | None] = mapped_column(Date)
    vo_name: Mapped[str | None] = mapped_column(String(200))
    clf_name: Mapped[str | None] = mapped_column(String(200))
    bank_account: Mapped[str | None] = mapped_column(EncryptedString)
    bank_account_masked: Mapped[str | None] = mapped_column(String(30))
    total_savings: Mapped[int] = mapped_column(BigInteger, default=0)  # paise
    existing_loan_outstanding: Mapped[int] = mapped_column(BigInteger, default=0)  # paise
    repayment_status: Mapped[str | None] = mapped_column(String(30))  # regular / irregular / none
    umed_code: Mapped[str | None] = mapped_column(String(50))
    assigned_crp_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"), index=True)


class ShgMember(CommonMixin, Base):
    __tablename__ = "shg_member"
    shg_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shg.id"), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"))
    name: Mapped[str] = mapped_column(String(150))
    age: Mapped[int | None] = mapped_column(Integer)
    mobile: Mapped[str | None] = mapped_column(EncryptedString)
    education: Mapped[str | None] = mapped_column(String(100))
    skills: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    experience: Mapped[str | None] = mapped_column(Text)
    role_in_shg: Mapped[str | None] = mapped_column(
        String(30)
    )  # president/secretary/treasurer/member
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consent_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("user.id"))
