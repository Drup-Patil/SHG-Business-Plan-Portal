import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CommonMixin


class District(CommonMixin, Base):
    __tablename__ = "district"
    name_en: Mapped[str] = mapped_column(String(100))
    name_mr: Mapped[str] = mapped_column(String(100))
    code: Mapped[str] = mapped_column(String(20), unique=True)


class Taluka(CommonMixin, Base):
    __tablename__ = "taluka"
    district_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("district.id"), index=True)
    name_en: Mapped[str] = mapped_column(String(100))
    name_mr: Mapped[str] = mapped_column(String(100))


class GramPanchayat(CommonMixin, Base):
    __tablename__ = "gram_panchayat"
    taluka_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("taluka.id"), index=True)
    name_en: Mapped[str] = mapped_column(String(100))
    name_mr: Mapped[str] = mapped_column(String(100))
    lgd_code: Mapped[str | None] = mapped_column(String(20), unique=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)  # short code for plan_no, e.g. SUPA


class BankBranch(CommonMixin, Base):
    __tablename__ = "bank_branch"
    bank_name: Mapped[str] = mapped_column(String(150))
    branch_name: Mapped[str] = mapped_column(String(150))
    ifsc: Mapped[str] = mapped_column(String(11), unique=True)
    gp_ids: Mapped[list[uuid.UUID]] = mapped_column(ARRAY(UUID(as_uuid=True)), default=list)
