"""Odrzucone sugestie biblioteki są osobiste: unikalność po (projekt, odcisk, osoba).

Revision ID: a41c7d09e3b2
Revises: 3537f4c12e45
Create Date: 2026-12-14 23:00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "a41c7d09e3b2"
down_revision: str | None = "3537f4c12e45"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("uq_reuse_dismissals_project_id_fingerprint", "reuse_dismissals", type_="unique")
    op.create_unique_constraint(
        "uq_reuse_dismissals_project_id_fingerprint_dismissed_by",
        "reuse_dismissals",
        ["project_id", "fingerprint", "dismissed_by"],
    )


def downgrade() -> None:
    # Po cofnięciu zostaje jedno odrzucenie na odcisk (najstarsze).
    op.execute(
        "DELETE FROM reuse_dismissals a USING reuse_dismissals b"
        " WHERE a.project_id = b.project_id AND a.fingerprint = b.fingerprint AND (a.created_at, a.id) > (b.created_at, b.id)"
    )
    op.drop_constraint("uq_reuse_dismissals_project_id_fingerprint_dismissed_by", "reuse_dismissals", type_="unique")
    op.create_unique_constraint(
        "uq_reuse_dismissals_project_id_fingerprint", "reuse_dismissals", ["project_id", "fingerprint"]
    )
