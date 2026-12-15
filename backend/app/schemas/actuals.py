import uuid

from pydantic import BaseModel, Field


class ActualIn(BaseModel):
    units_produced: int = Field(default=0, ge=0)
    revenue: int = Field(ge=0)  # paise
    expenses: int = Field(ge=0)  # paise
    # {shg_member_id: paise}; leave empty to use wage + equal share of profit
    member_incomes: dict[uuid.UUID, int] | None = None


class ActualRow(BaseModel):
    month: str
    planned_revenue: int | None
    actual_revenue: int
    planned_profit: int | None
    actual_profit: int
    actual_expenses: int
    planned_units: float | None
    actual_units: int
    variance: int | None
    variance_pct: float | None
    below: bool
    member_incomes: dict[str, int]


class MemberIncome(BaseModel):
    shg_member_id: uuid.UUID
    name: str
    planned_monthly: int | None
    last_window_income: int
    months_recorded: int
    lakhpati: bool


class ActualsOut(BaseModel):
    open: bool  # entry allowed (status disbursed / active, FR-11.1)
    can_edit: bool
    rows: list[ActualRow]
    alert: bool
    alert_months: list[str]
    total_planned_profit: int
    total_actual_profit: int
    members: list[MemberIncome]
    alert_profit_pct: float
    lakhpati_income: int
    window_months: int
