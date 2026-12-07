"""adresaci pytan: tekst -> lista ze slownika

Revision ID: b5399136bf22
Revises: 9f1c2ccbd518
Create Date: 2026-12-07 22:02:06.835674
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "b5399136bf22"
down_revision: str | None = "9f1c2ccbd518"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Dawne, wpisywane ręcznie nazwy → nazwy ze słownika.
ALIASES = {
    "biznes": "Biznes/Produkt",
    "produkt": "Biznes/Produkt",
    "it": "IT/Architektura",
    "architektura": "IT/Architektura",
}


def upgrade() -> None:
    op.add_column(
        "story_questions",
        sa.Column("addressees", postgresql.ARRAY(sa.String(length=60)), server_default="{}", nullable=False),
    )
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id, addressee FROM story_questions WHERE addressee IS NOT NULL")).all()
    for qid, raw in rows:
        names: list[str] = []
        for part in raw.split(","):
            name = part.strip()
            name = ALIASES.get(name.lower(), name)
            if name and name not in names:
                names.append(name[:60])
        conn.execute(sa.text("UPDATE story_questions SET addressees = :a WHERE id = :id"), {"a": names, "id": qid})
    op.drop_column("story_questions", "addressee")


def downgrade() -> None:
    op.add_column("story_questions", sa.Column("addressee", sa.String(length=200), nullable=True))
    op.execute("UPDATE story_questions SET addressee = NULLIF(array_to_string(addressees, ', '), '')")
    op.drop_column("story_questions", "addressees")
