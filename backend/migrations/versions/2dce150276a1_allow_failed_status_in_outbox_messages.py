
"""allow failed status in outbox messages

Revision ID: 2dce150276a1
Revises: a3bb6a965120
Create Date: 2026-12-23 02:26:53.392265

"""

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "2dce150276a1"
down_revision: Union[str, Sequence[str], None] = "a3bb6a965120"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Allow failed status in OutboxMessages."""
    op.drop_constraint(
        "CK_OutboxMessages_Status",
        "OutboxMessages",
        type_="check",
    )

    op.create_check_constraint(
        "CK_OutboxMessages_Status",
        "OutboxMessages",
        "[Status] IN ('pending', 'processing', 'published', 'failed')",
    )


def downgrade() -> None:
    """Restore the previous allowed statuses."""
    op.drop_constraint(
        "CK_OutboxMessages_Status",
        "OutboxMessages",
        type_="check",
    )

    op.create_check_constraint(
        "CK_OutboxMessages_Status",
        "OutboxMessages",
        "[Status] IN ('pending', 'processing', 'published')",
    )
