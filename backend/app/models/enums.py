from enum import StrEnum

from sqlalchemy import Enum as SAEnum


def pg_enum(enum_cls: type[StrEnum], name: str) -> SAEnum:
    """VARCHAR + CHECK constraint storing the lowercase values.

    Not a native PG enum: shared enums across tables break autogenerate, and adding a
    status later (like bank_review) needs no ALTER TYPE.
    """
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=30,
        values_callable=lambda e: [m.value for m in e],
    )


class Role(StrEnum):
    SHG_MEMBER = "shg_member"
    SHG_LEADER = "shg_leader"
    CRP = "crp"
    BANK_OFFICER = "bank_officer"
    GP_OFFICER = "gp_officer"
    BLOCK_OFFICER = "block_officer"
    ADMIN = "admin"


class Language(StrEnum):
    MR = "mr"
    EN = "en"


class ScopeType(StrEnum):
    SHG = "shg"
    GP = "gp"
    TALUKA = "taluka"
    DISTRICT = "district"
    BRANCH = "branch"


class TemplateCategory(StrEnum):
    FOOD_PROCESSING = "food_processing"
    LIVESTOCK = "livestock"
    AGRI_ALLIED = "agri_allied"
    MANUFACTURING = "manufacturing"
    TEXTILES = "textiles"
    SERVICES = "services"


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class PlanStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    RETURNED = "returned"
    CRP_APPROVED = "crp_approved"
    SENT_TO_BANK = "sent_to_bank"
    BANK_REVIEW = "bank_review"  # added: bank officer "Under review" (FR-10.4)
    BANK_QUERY = "bank_query"
    SANCTIONED = "sanctioned"
    REJECTED = "rejected"
    DISBURSED = "disbursed"
    ACTIVE = "active"
    CLOSED = "closed"


class Viability(StrEnum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


class MatchResult(StrEnum):
    ELIGIBLE = "eligible"
    MAYBE = "maybe"
    NOT_ELIGIBLE = "not_eligible"


class TicketStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
