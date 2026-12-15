import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.crypto import normalize_mobile

RepaymentStatus = Literal["regular", "irregular", "overdue", "none"]
ShgRole = Literal["president", "secretary", "treasurer", "member"]


def _check_mobile(v: str | None) -> str | None:
    if v is None or v == "":
        return None
    v = normalize_mobile(v)
    if len(v) != 10:
        raise ValueError("mobile must have 10 digits")
    return v


class ShgBase(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    village: str = Field(min_length=2, max_length=150)
    formation_date: date | None = None
    vo_name: str | None = Field(default=None, max_length=200)
    clf_name: str | None = Field(default=None, max_length=200)
    total_savings: int = Field(default=0, ge=0, description="paise")
    existing_loan_outstanding: int = Field(default=0, ge=0, description="paise")
    repayment_status: RepaymentStatus | None = None
    umed_code: str | None = Field(default=None, max_length=50)


class ShgCreate(ShgBase):
    gp_id: uuid.UUID
    bank_account: str | None = Field(default=None, pattern=r"^\d{9,18}$")
    assigned_crp_id: uuid.UUID | None = None  # admin only; a CRP creating an SHG is assigned


class ShgUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    village: str | None = Field(default=None, min_length=2, max_length=150)
    formation_date: date | None = None
    vo_name: str | None = None
    clf_name: str | None = None
    bank_account: str | None = Field(default=None, pattern=r"^\d{9,18}$")
    total_savings: int | None = Field(default=None, ge=0)
    existing_loan_outstanding: int | None = Field(default=None, ge=0)
    repayment_status: RepaymentStatus | None = None
    umed_code: str | None = None


class ShgOut(ShgBase):
    id: uuid.UUID
    gp_id: uuid.UUID
    gp_name_mr: str
    gp_name_en: str
    bank_account_masked: str | None
    assigned_crp_id: uuid.UUID | None
    member_count: int
    plan_count: int
    active_business_count: int


class MemberBase(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    age: int | None = Field(default=None, ge=18, le=100)
    education: str | None = Field(default=None, max_length=100)
    skills: list[str] = Field(default_factory=list)
    experience: str | None = None
    role_in_shg: ShgRole = "member"


class MemberCreate(MemberBase):
    mobile: str | None = None
    consent: bool = False  # FR-4.3: consent captured now, by the logged-in user

    @field_validator("mobile")
    @classmethod
    def _mobile(cls, v: str | None) -> str | None:
        return _check_mobile(v)


class MemberUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    age: int | None = Field(default=None, ge=18, le=100)
    mobile: str | None = None
    education: str | None = None
    skills: list[str] | None = None
    experience: str | None = None
    role_in_shg: ShgRole | None = None
    consent: bool | None = None

    @field_validator("mobile")
    @classmethod
    def _mobile(cls, v: str | None) -> str | None:
        return _check_mobile(v)


class MemberOut(MemberBase):
    id: uuid.UUID
    shg_id: uuid.UUID
    mobile_masked: str | None
    has_login: bool
    consent_at: datetime | None
    consent_by: uuid.UUID | None
