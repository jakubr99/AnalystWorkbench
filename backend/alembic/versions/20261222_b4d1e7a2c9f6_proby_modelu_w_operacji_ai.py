"""Zużycie AI: zapytania operacji w podziale na modele (także nieudane i na modelu zapasowym).

Revision ID: b4d1e7a2c9f6
Revises: a17c0e5d9b21
Create Date: 2026-12-22 21:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b4d1e7a2c9f6"
down_revision: str | None = "a17c0e5d9b21"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("ai_operations", sa.Column("model_calls", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("ai_operations", "model_calls")
