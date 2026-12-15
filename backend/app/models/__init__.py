"""Import every model so Alembic autogenerate sees all 23 tables."""

from app.models.base import Base
from app.models.catalog import BusinessTemplate, Scheme
from app.models.geography import BankBranch, District, GramPanchayat, Taluka
from app.models.plan import (
    BusinessPlan,
    PlanComment,
    PlanDocument,
    PlanMember,
    PlanScheme,
    PlanStatusEvent,
    PlanVersion,
)
from app.models.shg import Shg, ShgMember
from app.models.tracking import ActualEntry, AuditLog, Notification, Setting, SupportTicket
from app.models.user import OtpRequest, User, UserScope

__all__ = [
    "Base", "District", "Taluka", "GramPanchayat", "BankBranch", "User", "UserScope",
    "OtpRequest", "Shg", "ShgMember", "BusinessTemplate", "Scheme", "BusinessPlan",
    "PlanVersion", "PlanMember", "PlanScheme", "PlanStatusEvent", "PlanComment", "PlanDocument",
    "ActualEntry", "Notification", "SupportTicket", "AuditLog", "Setting",
]
