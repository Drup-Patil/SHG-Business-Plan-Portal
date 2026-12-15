"""Plan wizard data (stored in plan_version.data) and API shapes. Money is paise."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import PlanStatus, Viability
from app.schemas.template import CapitalItem, FixedCost, RawMaterial

STEP_KEYS = ["details", "capital", "running", "production", "sales", "funding",
             "market", "risks", "licences"]


class PlanMemberIn(BaseModel):
    shg_member_id: uuid.UUID
    role_in_business: str | None = Field(default=None, max_length=100)
    monthly_wage: int = Field(default=0, ge=0)


ApplicantType = Literal["shg", "individual_woman", "group"]
UnitStatus = Literal["new", "existing"]


class DetailsStep(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    applicant_type: ApplicantType = "shg"  # used by scheme matching (FR-8.2)
    unit_status: UnitStatus = "new"
    products: str | None = Field(default=None, max_length=500)
    place: str | None = Field(default=None, max_length=300)
    start_month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    members: list[PlanMemberIn] = Field(default_factory=list)


class CapitalStep(BaseModel):
    items: list[CapitalItem] = Field(default_factory=list)


class RunningStep(BaseModel):
    raw_materials: list[RawMaterial] = Field(default_factory=list)
    packaging_per_unit: int = Field(default=0, ge=0)
    fixed_costs: list[FixedCost] = Field(default_factory=list)


class ProductionStep(BaseModel):
    unit_mr: str = Field(min_length=1, max_length=50)
    unit_en: str = Field(min_length=1, max_length=50)
    units_per_day: float = Field(ge=0)
    working_days: int = Field(ge=1, le=31)
    capacity_utilisation: list[float] = Field(min_length=3, max_length=3)
    seasonal_factors: list[float] = Field(min_length=12, max_length=12)
    market_price: int = Field(ge=0)
    target_margin: float = Field(ge=0, le=5)
    selling_price: int = Field(ge=0)
    working_capital_months: int = Field(ge=1, le=3)


class LoanIn(BaseModel):
    amount: int = Field(default=0, ge=0)
    annual_rate: float = Field(default=0.11, ge=0, le=0.5)
    tenure_months: int = Field(default=36, ge=1, le=120)


class FundingStep(BaseModel):
    own_contribution: int = Field(default=0, ge=0)
    shg_loan: LoanIn = Field(default_factory=LoanIn)
    bank_loan: LoanIn = Field(default_factory=LoanIn)
    subsidy: int = Field(default=0, ge=0)  # filled from scheme matching (Task 6)


BUYER_KEYS = ["weekly_market", "local_shops", "hotels", "institutions", "door_to_door",
              "wholesalers", "exhibitions", "online", "other"]
Buyer = Literal["weekly_market", "local_shops", "hotels", "institutions", "door_to_door",
                "wholesalers", "exhibitions", "online", "other"]


class MarketStep(BaseModel):
    """Step 7: who will buy and how the group will sell."""
    buyers: list[Buyer] = Field(default_factory=list)
    selling_plan: str | None = Field(default=None, max_length=1000)
    competition: str | None = Field(default=None, max_length=1000)
    tips: str | None = Field(default=None, max_length=1000)  # from the template


class RiskItem(BaseModel):
    risk_mr: str = Field(max_length=300)
    risk_en: str = Field(default="", max_length=300)
    solution_mr: str = Field(default="", max_length=500)
    solution_en: str = Field(default="", max_length=500)
    checked: bool = False  # the group has a plan for this risk


class RisksStep(BaseModel):
    items: list[RiskItem] = Field(default_factory=list)


class LicenceItem(BaseModel):
    name_mr: str = Field(max_length=200)
    name_en: str = Field(default="", max_length=200)
    authority: str | None = Field(default=None, max_length=200)
    cost: int = Field(default=0, ge=0)  # paise, information only
    status: Literal["needed", "applied", "have"] = "needed"


class LicencesStep(BaseModel):
    items: list[LicenceItem] = Field(default_factory=list)


class PlanData(BaseModel):
    details: DetailsStep
    capital: CapitalStep
    running: RunningStep
    production: ProductionStep
    funding: FundingStep
    market: MarketStep = Field(default_factory=MarketStep)
    risks: RisksStep = Field(default_factory=RisksStep)
    licences: LicencesStep = Field(default_factory=LicencesStep)


STEP_MODELS: dict[str, type[BaseModel] | None] = {
    "details": DetailsStep, "capital": CapitalStep, "running": RunningStep,
    "production": ProductionStep, "funding": FundingStep,
    "market": MarketStep, "risks": RisksStep, "licences": LicencesStep, "sales": None,
}


class PlanCreate(BaseModel):
    shg_id: uuid.UUID
    template_id: uuid.UUID | None = None
    copy_from_plan_id: uuid.UUID | None = None  # FR-6.7
    title: str | None = Field(default=None, max_length=200)


class PlanCard(BaseModel):
    id: uuid.UUID
    plan_no: str
    title: str
    status: PlanStatus
    viability: Viability | None
    shg_id: uuid.UUID
    shg_name: str
    gp_name_mr: str
    gp_name_en: str
    template_code: str | None
    total_project_cost: int | None
    avg_monthly_profit: int | None
    loan_amount: int | None
    updated_at: datetime


class PlanOut(PlanCard):
    template_id: uuid.UUID | None
    version_no: int
    locked: bool
    editable: bool
    actions: list[str] = []  # workflow actions open to this user (FR-10)
    current_version_no: int | None = None  # set when viewing an older version
    bank_branch_id: uuid.UUID | None = None
    sanctioned_amount: int | None = None
    sanctioned_on: date | None = None
    disbursed_amount: int | None = None
    disbursed_on: date | None = None
    data: dict
    results: dict
    viability_detail: dict | None


class CalcPreviewIn(BaseModel):
    data: PlanData | None = None  # unsaved wizard data for a live preview


class CalcOut(BaseModel):
    results: dict
    viability: dict


class SchemeMatchOut(BaseModel):
    scheme_id: uuid.UUID
    code: str
    name_mr: str
    name_en: str
    description_mr: str | None
    description_en: str | None
    official_url: str | None
    result: str  # eligible / maybe / not_eligible
    reasons: list[dict]  # {code, params, message_mr, message_en}
    notes: list[dict]
    subsidy_amount: int
    documents: list[dict]
    applied: bool


class ApplySchemeOut(BaseModel):
    plan: dict
    applied_scheme_id: uuid.UUID | None
