"""Integracje przez skrzynkę propozycji (iteracja 14, ADR-30): pochodzenie propozycji, outbox wysyłki, zestawienia
i miejsce publikacji w Confluence, ustawienia integracji projektu.

- `proposals.origin` (`ai` | `integration`), `operation_id` może być pusty dla propozycji z integracji
  (ograniczenie `ck_proposals_operation`), `external_link_id` i `external_ref` — element systemu.
- `integration_outbox` — zadania wysyłki z ponawianiem (wątek roboczy z ADR-20).
- `external_links.subject_meta` (zestawienie storek / elementów biblioteki) i `container` (przestrzeń Confluence);
  ograniczenie `ck_external_links_subject` dopuszcza `collection`.
- `projects.integration_settings` (JSON).

W dół: propozycje z integracji, zestawienia i kolejka wysyłki są usuwane (cofnięcie tylko awaryjne).

Revision ID: fb7ac4fe458d
Revises: ddd04b77d13d
Create Date: 2026-12-20 22:59:18.991583
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "fb7ac4fe458d"
down_revision: str | None = "ddd04b77d13d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

proposal_origin = postgresql.ENUM("ai", "integration", name="proposal_origin")
outbox_status = postgresql.ENUM("queued", "retrying", "sent", "failed", name="outbox_status")
integration_system = postgresql.ENUM("jira", "confluence", "teams", name="integration_system", create_type=False)

SUBJECT_OLD = (
    "(subject_type = 'artifact' AND artifact_id IS NOT NULL)"
    " OR (subject_type = 'question_register' AND artifact_id IS NULL)"
    " OR (subject_type = 'process_spec' AND process_id IS NOT NULL)"
)
SUBJECT_NEW = SUBJECT_OLD + " OR (subject_type = 'collection' AND artifact_id IS NULL AND subject_meta IS NOT NULL)"


def upgrade() -> None:
    bind = op.get_bind()
    proposal_origin.create(bind, checkfirst=True)
    outbox_status.create(bind, checkfirst=True)

    op.create_table(
        "integration_outbox",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("system", integration_system, nullable=False),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("subject_key", sa.String(length=200), nullable=False),
        sa.Column("subject_label", sa.String(length=300), nullable=False),
        sa.Column("artifact_id", sa.UUID(), nullable=True),
        sa.Column("link_id", sa.UUID(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("status", postgresql.ENUM(name="outbox_status", create_type=False), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("result_external_id", sa.String(length=200), nullable=True),
        sa.Column("requested_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["artifact_id"], ["artifacts.id"], name=op.f("fk_integration_outbox_artifact_id_artifacts"),
            ondelete="CASCADE",
        ),  # fmt: skip
        sa.ForeignKeyConstraint(
            ["link_id"], ["external_links.id"], name=op.f("fk_integration_outbox_link_id_external_links"),
            ondelete="SET NULL",
        ),  # fmt: skip
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], name=op.f("fk_integration_outbox_project_id_projects"),
            ondelete="CASCADE",
        ),  # fmt: skip
        sa.ForeignKeyConstraint(
            ["requested_by"], ["users.id"], name=op.f("fk_integration_outbox_requested_by_users"),
            ondelete="SET NULL",
        ),  # fmt: skip
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], name=op.f("fk_integration_outbox_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),  # fmt: skip
        sa.PrimaryKeyConstraint("id", name=op.f("pk_integration_outbox")),
    )
    op.create_index(op.f("ix_integration_outbox_project_id"), "integration_outbox", ["project_id"], unique=False)
    op.create_index(
        "ix_integration_outbox_status_next", "integration_outbox", ["status", "next_attempt_at"], unique=False
    )
    op.create_index(op.f("ix_integration_outbox_workspace_id"), "integration_outbox", ["workspace_id"], unique=False)

    op.add_column("external_links", sa.Column("subject_meta", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column("external_links", sa.Column("container", sa.String(length=200), nullable=True))
    op.drop_constraint(op.f("ck_external_links_subject"), "external_links", type_="check")
    op.create_check_constraint(op.f("ck_external_links_subject"), "external_links", SUBJECT_NEW)

    op.add_column(
        "projects",
        sa.Column(
            "integration_settings", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
    )

    op.add_column(
        "proposals",
        sa.Column(
            "origin", postgresql.ENUM(name="proposal_origin", create_type=False), server_default="ai", nullable=False
        ),
    )
    op.add_column("proposals", sa.Column("external_link_id", sa.UUID(), nullable=True))
    op.add_column("proposals", sa.Column("external_ref", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.alter_column("proposals", "operation_id", existing_type=sa.UUID(), nullable=True)
    op.create_check_constraint(
        op.f("ck_proposals_operation"), "proposals", "origin = 'integration' OR operation_id IS NOT NULL"
    )
    op.create_index(op.f("ix_proposals_external_link_id"), "proposals", ["external_link_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_proposals_external_link_id_external_links"), "proposals", "external_links",
        ["external_link_id"], ["id"], ondelete="SET NULL",
    )  # fmt: skip


def downgrade() -> None:
    # Wersje artefaktów wskazują propozycje (`artifact_versions.proposal_id`, SET NULL) — usunięcie jest bezpieczne.
    op.execute("DELETE FROM proposals WHERE origin = 'integration'")
    op.drop_constraint(op.f("fk_proposals_external_link_id_external_links"), "proposals", type_="foreignkey")
    op.drop_index(op.f("ix_proposals_external_link_id"), table_name="proposals")
    op.drop_constraint(op.f("ck_proposals_operation"), "proposals", type_="check")
    op.alter_column("proposals", "operation_id", existing_type=sa.UUID(), nullable=False)
    op.drop_column("proposals", "external_ref")
    op.drop_column("proposals", "external_link_id")
    op.drop_column("proposals", "origin")
    op.drop_column("projects", "integration_settings")
    op.execute("DELETE FROM external_links WHERE subject_type = 'collection'")
    op.drop_constraint(op.f("ck_external_links_subject"), "external_links", type_="check")
    op.create_check_constraint(op.f("ck_external_links_subject"), "external_links", SUBJECT_OLD)
    op.drop_column("external_links", "container")
    op.drop_column("external_links", "subject_meta")
    op.drop_index(op.f("ix_integration_outbox_workspace_id"), table_name="integration_outbox")
    op.drop_index("ix_integration_outbox_status_next", table_name="integration_outbox")
    op.drop_index(op.f("ix_integration_outbox_project_id"), table_name="integration_outbox")
    op.drop_table("integration_outbox")
    bind = op.get_bind()
    outbox_status.drop(bind, checkfirst=True)
    proposal_origin.drop(bind, checkfirst=True)
