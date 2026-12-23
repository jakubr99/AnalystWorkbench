"""Trwałe usuwanie przestrzeni, projektów i procesów (ADR-35).

Dziennik audytu jest tylko do dopisywania, a klucz obcy `audit_events.workspace_id` z `ON DELETE SET NULL` zmieniałby
wpisy przy usunięciu przestrzeni (wyzwalacz blokował całe usunięcie). Klucz obcy znika, identyfikator we wpisach
zostaje. `deleted_objects` pamięta, do którego projektu należały usunięte obiekty — historia nadal ukrywa ich wpisy
przed osobami spoza projektu (ADR-32).

Revision ID: c3f8a1d6e4b7
Revises: b4d1e7a2c9f6
Create Date: 2026-12-23 00:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c3f8a1d6e4b7"
down_revision: str | None = "b4d1e7a2c9f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("fk_audit_events_workspace_id_workspaces"), "audit_events", type_="foreignkey")
    op.create_table(
        "deleted_objects",
        sa.Column("object_id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.PrimaryKeyConstraint("object_id", name=op.f("pk_deleted_objects")),
    )
    op.create_index(op.f("ix_deleted_objects_workspace_id"), "deleted_objects", ["workspace_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_deleted_objects_workspace_id"), table_name="deleted_objects")
    op.drop_table("deleted_objects")
    # NOT VALID: wpisy usuniętych przestrzeni zostają (dziennika nie wolno zmieniać), klucz pilnuje tylko nowych.
    op.execute(
        "ALTER TABLE audit_events ADD CONSTRAINT fk_audit_events_workspace_id_workspaces "
        "FOREIGN KEY (workspace_id) REFERENCES workspaces (id) ON DELETE SET NULL NOT VALID"
    )
