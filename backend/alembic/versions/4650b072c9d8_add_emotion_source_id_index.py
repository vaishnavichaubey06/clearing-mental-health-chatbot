
"""add emotion source id index

Revision ID: 4650b072c9d8
Revises: a9b0d0272c47
"""

from typing import Sequence, Union

from alembic import op

revision: str = "4650b072c9d8"
down_revision: Union[str, Sequence[str], None] = "a9b0d0272c47"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_emotion_logs_source_id",
        "emotion_logs",
        ["source_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_emotion_logs_source_id",
        table_name="emotion_logs",
    )
