
"""add yoga session configuration fields

Revision ID: eb28400f81aa
Revises: 490fa37f78ea
"""

from alembic import op
import sqlalchemy as sa


revision = "eb28400f81aa"
down_revision = "490fa37f78ea"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("yoga_sessions") as batch_op:

        batch_op.add_column(
            sa.Column(
                "practice_mode",
                sa.String(length=20),
                nullable=False,
                server_default="manual",
            )
        )

        batch_op.add_column(
            sa.Column(
                "planned_duration_seconds",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )

        batch_op.add_column(
            sa.Column(
                "paused_duration_seconds",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )


def downgrade():
    with op.batch_alter_table("yoga_sessions") as batch_op:

        batch_op.drop_column("paused_duration_seconds")
        batch_op.drop_column("planned_duration_seconds")
        batch_op.drop_column("practice_mode")
