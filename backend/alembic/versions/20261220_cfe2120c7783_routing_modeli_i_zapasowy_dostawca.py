"""Routing modeli i zapasowy dostawca (iteracja 11, ADR-26): poziom modelu i dostawca operacji AI.

Revision ID: cfe2120c7783
Revises: f0c6710ef1b4
Create Date: 2026-12-20 11:42:49.910556
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "cfe2120c7783"
down_revision: str | None = "f0c6710ef1b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ai_tier = postgresql.ENUM("small", "medium", "large", name="ai_tier")
ai_provider_slot = postgresql.ENUM("primary", "secondary", name="ai_provider_slot")


def upgrade() -> None:
    ai_tier.create(op.get_bind(), checkfirst=True)
    ai_provider_slot.create(op.get_bind(), checkfirst=True)
    op.add_column("ai_operations", sa.Column("tier", ai_tier, nullable=True))
    op.add_column(
        "ai_operations", sa.Column("provider_slot", ai_provider_slot, server_default="primary", nullable=False)
    )
    # Dotychczasowe operacje: poziom, z którego faktycznie korzystały (ekstrakcja — duży, asystent storki — średni).
    op.execute(
        "UPDATE ai_operations SET tier = CASE WHEN kind::text = 'extract_from_source' THEN 'large' "
        "ELSE 'medium' END::ai_tier"
    )


def downgrade() -> None:
    op.drop_column("ai_operations", "provider_slot")
    op.drop_column("ai_operations", "tier")
    ai_provider_slot.drop(op.get_bind(), checkfirst=True)
    ai_tier.drop(op.get_bind(), checkfirst=True)
