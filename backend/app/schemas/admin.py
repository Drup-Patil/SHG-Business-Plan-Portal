import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import Language, Role, ScopeType, TicketStatus


# ---------- users ----------
class ScopeIn(BaseModel):
    scope_type: ScopeType
    scope_id: uuid.UUID


class ScopeOut(ScopeIn):
    label_mr: str
    label_en: str


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    mobile: str = Field(min_length=10, max_length=15)
    role: Role
    language: Language = Language.MR
    password: str | None = Field(default=None, min_length=8, max_length=72)  # staff only
    scopes: list[ScopeIn] = Field(default_factory=list)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    role: Role | None = None
    language: Language | None = None
    is_active: bool | None = None
    scopes: list[ScopeIn] | None = None


class UserAdminOut(BaseModel):
    id: uuid.UUID
    name: str
    mobile_masked: str
    role: Role
    language: Language
    is_active: bool
    uses_otp: bool
    last_login_at: datetime | None
    created_at: datetime
    scopes: list[ScopeOut]


class Option(BaseModel):
    id: uuid.UUID
    name_mr: str
    name_en: str


class ScopeOptions(BaseModel):
    district: list[Option]
    taluka: list[Option]
    gp: list[Option]
    branch: list[Option]
    shg: list[Option]


# ---------- schemes ----------
class DocItem(BaseModel):
    name_mr: str = Field(min_length=1, max_length=200)
    name_en: str = Field(default="", max_length=200)


class SchemeIn(BaseModel):
    code: str = Field(min_length=2, max_length=50, pattern=r"^[a-z0-9_]+$")
    name_mr: str = Field(min_length=2, max_length=200)
    name_en: str = Field(min_length=2, max_length=200)
    description_mr: str | None = Field(default=None, max_length=2000)
    description_en: str | None = Field(default=None, max_length=2000)
    official_url: str | None = Field(default=None, max_length=300, pattern=r"^https://")
    rules: dict = Field(default_factory=dict)
    subsidy_pct: float = Field(default=0, ge=0, le=100)
    subsidy_cap: int | None = Field(default=None, ge=0)  # paise
    own_contribution_pct: float = Field(default=0, ge=0, le=100)
    documents: list[DocItem] = Field(default_factory=list)
    is_active: bool = True


class SchemeAdminOut(SchemeIn):
    id: uuid.UUID
    updated_at: datetime


# ---------- settings ----------
class SettingOut(BaseModel):
    key: str
    value: dict
    defaults: dict
    description: str | None
    updated_at: datetime | None


# ---------- geography ----------
class GpUpdate(BaseModel):
    name_mr: str | None = Field(default=None, min_length=2, max_length=100)
    name_en: str | None = Field(default=None, min_length=2, max_length=100)
    lgd_code: str | None = Field(default=None, max_length=20)


class BranchIn(BaseModel):
    bank_name: str = Field(min_length=2, max_length=150)
    branch_name: str = Field(min_length=2, max_length=150)
    ifsc: str = Field(pattern=r"^[A-Z]{4}0[A-Z0-9]{6}$")
    gp_ids: list[uuid.UUID] = Field(default_factory=list)


# ---------- audit ----------
class AuditOut(BaseModel):
    id: uuid.UUID
    at: datetime
    actor_id: uuid.UUID | None
    actor_name: str | None
    actor_role: str | None
    action: str
    entity: str
    entity_id: uuid.UUID | None
    before: dict | None
    after: dict | None
    ip: str | None


# ---------- support tickets ----------
class TicketIn(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=3, max_length=4000)


class TicketUpdate(BaseModel):
    status: TicketStatus | None = None
    response: str | None = Field(default=None, min_length=1, max_length=4000)


class TicketOut(BaseModel):
    id: uuid.UUID
    subject: str
    body: str
    status: TicketStatus
    raised_by_name: str
    raised_by_role: Role
    gp_name_mr: str | None
    gp_name_en: str | None
    response: str | None
    first_response_at: datetime | None
    resolved_at: datetime | None
    created_at: datetime
    due_at: datetime
    overdue: bool  # no reply and past due (FR-12.7 48-hour timer)
