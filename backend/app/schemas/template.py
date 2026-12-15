"""Business template shapes. `defaults` is validated so the admin JSON editor cannot break
the wizard or the calculation engine. Money is paise; quantities may be fractional."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Difficulty, TemplateCategory

CapitalKind = Literal["machinery", "setup", "licence", "other"]
FixedKey = Literal["electricity", "rent", "wages", "transport", "maintenance", "other"]


class CapitalItem(BaseModel):
    name_mr: str
    name_en: str
    kind: CapitalKind
    qty: float = Field(ge=0)
    rate: int = Field(ge=0, description="paise per item")


class RawMaterial(BaseModel):
    name_mr: str
    name_en: str
    unit_mr: str
    unit_en: str
    qty_per_unit: float = Field(ge=0, description="material qty per unit of output")
    rate: int = Field(ge=0, description="paise per material unit")


class FixedCost(BaseModel):
    key: FixedKey
    name_mr: str
    name_en: str
    monthly: int = Field(ge=0, description="paise per month")


class TemplateDefaults(BaseModel):
    unit_mr: str
    unit_en: str
    capital_items: list[CapitalItem] = Field(default_factory=list)
    raw_materials: list[RawMaterial] = Field(default_factory=list)
    packaging_per_unit: int = Field(default=0, ge=0)
    fixed_costs: list[FixedCost] = Field(default_factory=list)
    units_per_day: float = Field(gt=0)
    working_days: int = Field(ge=1, le=31)
    market_price: int = Field(ge=0, description="paise per unit")
    target_margin: float = Field(default=0.2, ge=0, le=5)
    seasonal_factors: list[float] = Field(default_factory=lambda: [1.0] * 12,
                                          min_length=12, max_length=12)
    working_capital_months: int = Field(default=1, ge=1, le=3)


class Licence(BaseModel):
    name_mr: str
    name_en: str
    authority: str | None = None
    cost: int = Field(default=0, ge=0)


class Risk(BaseModel):
    risk_mr: str
    risk_en: str
    solution_mr: str
    solution_en: str


class TemplateCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    code: str
    category: TemplateCategory
    name_en: str
    name_mr: str
    description_en: str | None
    description_mr: str | None
    image_url: str | None
    difficulty: Difficulty
    is_active: bool
    version: int
    typical_investment: int  # paise: total capital cost of the defaults
    typical_monthly_profit: int | None = None  # paise: average over 3 years, no loan


class TemplateDetail(TemplateCard):
    defaults: TemplateDefaults
    licences: list[Licence]
    risks: list[Risk]
    market_tips_mr: str | None
    market_tips_en: str | None


class TemplateIn(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_]{2,50}$")
    category: TemplateCategory
    name_en: str = Field(min_length=2, max_length=150)
    name_mr: str = Field(min_length=2, max_length=150)
    description_en: str | None = None
    description_mr: str | None = None
    image_url: str | None = None
    difficulty: Difficulty = Difficulty.EASY
    defaults: TemplateDefaults
    licences: list[Licence] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    market_tips_mr: str | None = None
    market_tips_en: str | None = None
    is_active: bool = True


class TemplateUpdate(BaseModel):
    category: TemplateCategory | None = None
    name_en: str | None = Field(default=None, min_length=2, max_length=150)
    name_mr: str | None = Field(default=None, min_length=2, max_length=150)
    description_en: str | None = None
    description_mr: str | None = None
    image_url: str | None = None
    difficulty: Difficulty | None = None
    defaults: TemplateDefaults | None = None
    licences: list[Licence] | None = None
    risks: list[Risk] | None = None
    market_tips_mr: str | None = None
    market_tips_en: str | None = None
    is_active: bool | None = None
