import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.crypto import normalize_mobile
from app.models.enums import Language, Role, ScopeType


class MobileIn(BaseModel):
    mobile: str = Field(examples=["9000000201"])

    @field_validator("mobile")
    @classmethod
    def _ten_digits(cls, v: str) -> str:
        v = normalize_mobile(v)
        if len(v) != 10:
            raise ValueError("mobile must have 10 digits")
        return v


class OtpRequestOut(BaseModel):
    sent: bool
    expires_in: int
    demo_otp: str | None = None  # only in demo mode (FR-1.1)


class OtpVerifyIn(MobileIn):
    otp: str = Field(pattern=r"^\d{6}$", examples=["123456"])


class RefreshIn(BaseModel):
    refresh_token: str


class ScopeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    scope_type: ScopeType
    scope_id: uuid.UUID


class MeOut(BaseModel):
    id: uuid.UUID
    name: str
    role: Role
    language: Language
    mobile_masked: str
    consent_at: datetime | None
    login_method: str  # "otp" for SHG women, "password" for staff
    scopes: list[ScopeOut]


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: MeOut


class MeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    language: Language | None = None


class ConsentIn(BaseModel):
    language: Language


class PasswordLoginIn(MobileIn):
    password: str = Field(min_length=1, max_length=128)


class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class PasswordResetIn(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)
