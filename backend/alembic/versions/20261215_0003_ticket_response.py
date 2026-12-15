"""Support ticket reply (FR-12.7)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("support_ticket", sa.Column("response", sa.Text(), nullable=True))
    op.add_column("support_ticket", sa.Column("responded_by", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "fk_support_ticket_responded_by_user", "support_ticket", "user", ["responded_by"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint("fk_support_ticket_responded_by_user", "support_ticket", type_="foreignkey")
    op.drop_column("support_ticket", "responded_by")
    op.drop_column("support_ticket", "response")
