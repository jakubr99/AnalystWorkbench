"""Integracje (ADR-21): powiązania z systemami zewnętrznymi i magazyn symulacji (Jira, Confluence, Teams).

Revision ID: 09545e5d962f
Revises: c59fe667a60a
Create Date: 2026-12-14 23:39:34.753324
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "09545e5d962f"
down_revision: str | None = "c59fe667a60a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SYSTEM = postgresql.ENUM("jira", "confluence", "teams", name="integration_system", create_type=False)
DIRECTION = postgresql.ENUM("outbound", "inbound", name="link_direction", create_type=False)


def upgrade() -> None:
    SYSTEM.create(op.get_bind(), checkfirst=True)
    DIRECTION.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "mock_external_records",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("system", SYSTEM, nullable=False),
        sa.Column("external_id", sa.String(length=200), nullable=False),
        sa.Column("project_key", sa.String(length=20), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_mock_external_records_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mock_external_records")),
        sa.UniqueConstraint(
            "workspace_id",
            "system",
            "external_id",
            name=op.f("uq_mock_external_records_workspace_id_system_external_id"),
        ),
    )
    op.create_index(
        op.f("ix_mock_external_records_workspace_id"), "mock_external_records", ["workspace_id"], unique=False
    )
    op.create_index(
        op.f("ix_mock_external_records_project_key"), "mock_external_records", ["project_key"], unique=False
    )
    op.create_table(
        "mock_system_state",
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("system", SYSTEM, nullable=False),
        sa.Column("outage", sa.Boolean(), nullable=False),
        sa.Column("next_number", sa.Integer(), nullable=False),
        sa.Column("loaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_mock_system_state_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("workspace_id", "system", name=op.f("pk_mock_system_state")),
    )
    op.create_table(
        "external_links",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("system", SYSTEM, nullable=False),
        sa.Column("external_id", sa.String(length=200), nullable=False),
        sa.Column("external_url", sa.String(length=500), nullable=True),
        sa.Column("external_kind", sa.String(length=40), nullable=False),
        sa.Column("subject_type", sa.String(length=30), nullable=False),
        sa.Column("artifact_id", sa.UUID(), nullable=True),
        sa.Column("process_id", sa.UUID(), nullable=True),
        sa.Column("direction", DIRECTION, nullable=False),
        sa.Column("synced_hash", sa.String(length=64), nullable=False),
        sa.Column("synced_remote_revision", sa.Integer(), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["artifact_id"], ["artifacts.id"], name=op.f("fk_external_links_artifact_id_artifacts"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_external_links_created_by_users"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["process_id"], ["processes.id"], name=op.f("fk_external_links_process_id_processes"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], name=op.f("fk_external_links_project_id_projects"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_external_links_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_external_links")),
        sa.UniqueConstraint(
            "workspace_id", "system", "external_id", name=op.f("uq_external_links_workspace_id_system_external_id")
        ),
        sa.CheckConstraint(
            "(subject_type = 'artifact' AND artifact_id IS NOT NULL)"
            " OR (subject_type = 'question_register' AND artifact_id IS NULL)"
            " OR (subject_type = 'process_spec' AND process_id IS NOT NULL)",
            name=op.f("ck_external_links_subject"),
        ),
    )
    op.create_index(op.f("ix_external_links_artifact_id"), "external_links", ["artifact_id"], unique=False)
    op.create_index(op.f("ix_external_links_project_id"), "external_links", ["project_id"], unique=False)
    op.create_index(op.f("ix_external_links_workspace_id"), "external_links", ["workspace_id"], unique=False)
    op.create_index(
        "uq_external_links_artifact_system",
        "external_links",
        ["artifact_id", "system"],
        unique=True,
        postgresql_where=sa.text("artifact_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_external_links_artifact_system",
        table_name="external_links",
        postgresql_where=sa.text("artifact_id IS NOT NULL"),
    )
    op.drop_index(op.f("ix_external_links_workspace_id"), table_name="external_links")
    op.drop_index(op.f("ix_external_links_project_id"), table_name="external_links")
    op.drop_index(op.f("ix_external_links_artifact_id"), table_name="external_links")
    op.drop_table("external_links")
    op.drop_table("mock_system_state")
    op.drop_index(op.f("ix_mock_external_records_workspace_id"), table_name="mock_external_records")
    op.drop_index(op.f("ix_mock_external_records_project_key"), table_name="mock_external_records")
    op.drop_table("mock_external_records")
    DIRECTION.drop(op.get_bind(), checkfirst=True)
    SYSTEM.drop(op.get_bind(), checkfirst=True)
