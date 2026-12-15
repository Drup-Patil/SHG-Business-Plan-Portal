from sqlalchemy import BigInteger, Boolean, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CommonMixin
from app.models.enums import Difficulty, TemplateCategory, pg_enum


class BusinessTemplate(CommonMixin, Base):
    __tablename__ = "business_template"
    code: Mapped[str] = mapped_column(String(50), unique=True)
    category: Mapped[TemplateCategory] = mapped_column(
        pg_enum(TemplateCategory, "template_category"), index=True
    )
    name_en: Mapped[str] = mapped_column(String(150))
    name_mr: Mapped[str] = mapped_column(String(150))
    description_en: Mapped[str | None] = mapped_column(Text)
    description_mr: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(300))
    difficulty: Mapped[Difficulty] = mapped_column(pg_enum(Difficulty, "difficulty"))
    # capital items, raw materials, running costs, units/day, working days, market price,
    # margin, seasonal factors, working-capital months (money inside as paise)
    defaults: Mapped[dict] = mapped_column(JSONB, default=dict)
    licences: Mapped[list] = mapped_column(JSONB, default=list)
    risks: Mapped[list] = mapped_column(JSONB, default=list)
    market_tips_mr: Mapped[str | None] = mapped_column(Text)
    market_tips_en: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class Scheme(CommonMixin, Base):
    __tablename__ = "scheme"
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name_en: Mapped[str] = mapped_column(String(200))
    name_mr: Mapped[str] = mapped_column(String(200))
    description_en: Mapped[str | None] = mapped_column(Text)
    description_mr: Mapped[str | None] = mapped_column(Text)
    official_url: Mapped[str | None] = mapped_column(String(300))
    rules: Mapped[dict] = mapped_column(JSONB, default=dict)  # eligibility rules as data
    subsidy_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0)
    subsidy_cap: Mapped[int | None] = mapped_column(BigInteger)  # paise
    own_contribution_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0)
    documents: Mapped[list] = mapped_column(JSONB, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
