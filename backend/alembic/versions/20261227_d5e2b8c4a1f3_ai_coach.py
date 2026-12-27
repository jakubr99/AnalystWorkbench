"""AI Coach (ADR-40): nowy rodzaj operacji AI — podsumowanie porad z panelu „Zużycie AI”.

Revision ID: d5e2b8c4a1f3
Revises: c3f8a1d6e4b7
Create Date: 2026-12-27 16:00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "d5e2b8c4a1f3"
down_revision: str | None = "c3f8a1d6e4b7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ALTER TYPE … ADD VALUE musi być zatwierdzone, zanim wartość zostanie użyta.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE ai_operation_kind ADD VALUE IF NOT EXISTS 'coach_summary'")


def downgrade() -> None:
    # Wartości typu enum w PostgreSQL nie da się łatwo usunąć — zostaje; znikają tylko operacje podsumowania
    # (nie tworzą propozycji ani wersji, więc nic innego od nich nie zależy).
    op.execute("DELETE FROM ai_operations WHERE kind::text = 'coach_summary'")
