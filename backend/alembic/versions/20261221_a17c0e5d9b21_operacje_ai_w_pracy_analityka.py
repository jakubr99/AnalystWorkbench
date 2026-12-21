"""Operacje AI w pracy analityka (iteracja 17, ADR-33): nowe rodzaje operacji AI.

Revision ID: a17c0e5d9b21
Revises: fb7ac4fe458d
Create Date: 2026-12-21 23:30:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "a17c0e5d9b21"
down_revision: str | None = "fb7ac4fe458d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_KINDS = ("story_rule_update", "story_questions", "story_test_scenarios", "step_suggest", "library_draft")


def upgrade() -> None:
    # ALTER TYPE … ADD VALUE musi być zatwierdzone, zanim wartości zostaną użyte.
    with op.get_context().autocommit_block():
        for value in NEW_KINDS:
            op.execute(f"ALTER TYPE ai_operation_kind ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    # Wartości typu enum w PostgreSQL nie da się łatwo usunąć — zostają; znikają operacje nowych rodzajów
    # i ich propozycje (pytania do storek, które czekały w skrzynce). Podpowiedzi kroku w treści propozycji
    # z integracji zostają jako zwykły tekst — bez operacji nie są już pokazywane jako wynik AI.
    kinds = ", ".join(f"'{k}'" for k in NEW_KINDS)
    op.execute(
        "DELETE FROM proposals WHERE operation_id IN "
        f"(SELECT id FROM ai_operations WHERE kind::text IN ({kinds}))"
    )
    op.execute(f"DELETE FROM ai_operations WHERE kind::text IN ({kinds})")
