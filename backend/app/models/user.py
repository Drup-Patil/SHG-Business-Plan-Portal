import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.crypto import EncryptedString
from app.models.base import Base, CommonMixin
from app.models.enums import Language, Role, ScopeType, pg_enum

OTP_ROLES = (Role.SHG_MEMBER, Role.SHG_LEADER)


class User(CommonMixin, Base):
    __tablename__ = "user"
    mobile: Mapped[str] = mapped_column(EncryptedString)
    mobile_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(150))
    role: Mapped[Role] = mapped_column(pg_enum(Role, "user_role"), index=True)
    language: Mapped[Language] = mapped_column(pg_enum(Language, "language"), default=Language.MR)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # FR-1.4
    # Bumped on logout; refresh tokens carrying an older version are rejected (FR-1.2).
    token_version: Mapped[int] = mapped_column(Integer, default=0)
    # Staff log in with a password; SHG women use OTP only.
    password_hash: Mapped[str | None] = mapped_column(String(200))
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def uses_otp(self) -> bool:
        return self.role in OTP_ROLES


class UserScope(CommonMixin, Base):
    __tablename__ = "user_scope"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id"), index=True)
    scope_type: Mapped[ScopeType] = mapped_column(pg_enum(ScopeType, "scope_type"))
    scope_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)


class OtpRequest(CommonMixin, Base):
    __tablename__ = "otp_request"
    mobile_hash: Mapped[str] = mapped_column(String(64), index=True)  # never store plain mobile
    otp_hash: Mapped[str] = mapped_column(String(128))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # FR-1.5
