from app.models import Base


def test_all_23_tables_registered():
    assert len(Base.metadata.tables) == 23


def test_plan_status_has_bank_review():
    from app.models.enums import PlanStatus

    assert PlanStatus.BANK_REVIEW.value == "bank_review"
