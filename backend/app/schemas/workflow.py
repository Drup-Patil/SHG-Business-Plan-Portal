import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import PlanStatus


class StatusIn(BaseModel):
    action: str = Field(max_length=30)
    remark: str | None = Field(default=None, max_length=2000)
    branch: uuid.UUID | None = None  # send_to_bank
    amount: int | None = Field(default=None, gt=0)  # paise: sanction / disburse
    on_date: date | None = None


class EventOut(BaseModel):
    id: uuid.UUID
    from_status: PlanStatus | None
    to_status: PlanStatus
    actor_name: str
    actor_role: str
    remark: str | None
    amount: int | None
    event_at: datetime


class CommentIn(BaseModel):
    step_key: str | None = Field(default=None, max_length=40)
    body: str = Field(min_length=1, max_length=2000)


class CommentOut(BaseModel):
    id: uuid.UUID
    step_key: str | None
    body: str
    author_name: str
    author_role: str
    version_no: int
    resolved: bool
    created_at: datetime


class VersionCard(BaseModel):
    version_no: int
    locked: bool
    created_at: datetime
    created_by_name: str | None
    viability: str | None
    total_project_cost: int | None
    current: bool


class NotificationOut(BaseModel):
    id: uuid.UUID
    type: str
    title_mr: str
    title_en: str
    link: str | None
    read_at: datetime | None
    created_at: datetime
