"""Źródła, fragmenty, operacje AI (kolejka) i propozycje; pochodzenie wersji artefaktu (ADR-19, ADR-20).

Revision ID: d971f617df82
Revises: 09545e5d962f
Create Date: 2026-12-15 18:40:45.522533
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

SOURCE_KIND = postgresql.ENUM("transcript", "document", "note", name="source_kind", create_type=False)
OPERATION_KIND = postgresql.ENUM("extract_from_source", name="ai_operation_kind", create_type=False)
OPERATION_STATUS = postgresql.ENUM(
    "queued", "running", "succeeded", "failed", name="ai_operation_status", create_type=False
)
PROPOSAL_KIND = postgresql.ENUM(
    "new_artifact", "update_artifact", "new_question", name="proposal_kind", create_type=False
)
PROPOSAL_STATUS = postgresql.ENUM(
    "pending", "accepted", "edited", "rejected", "superseded", name="proposal_status", create_type=False
)
# Istniejący typ — nie tworzymy go ani nie usuwamy.
ARTIFACT_TYPE = postgresql.ENUM(name="artifact_type", create_type=False)
NEW_ENUMS = (SOURCE_KIND, OPERATION_KIND, OPERATION_STATUS, PROPOSAL_KIND, PROPOSAL_STATUS)

revision: str = "d971f617df82"
down_revision: str | None = "09545e5d962f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for enum in NEW_ENUMS:
        enum.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "sources",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("process_id", sa.UUID(), nullable=True),
        sa.Column("kind", SOURCE_KIND, nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=True),
        sa.Column("media_type", sa.String(length=100), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("fragment_count", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("archived", sa.Boolean(), server_default="false", nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_sources_created_by_users"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["process_id"], ["processes.id"], name=op.f("fk_sources_process_id_processes"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], name=op.f("fk_sources_project_id_projects"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], name=op.f("fk_sources_workspace_id_workspaces"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sources")),
        sa.UniqueConstraint("project_id", "content_sha256", name=op.f("uq_sources_project_id_content_sha256")),
    )
    op.create_index(op.f("ix_sources_project_id"), "sources", ["project_id"], unique=False)
    op.create_index(op.f("ix_sources_workspace_id"), "sources", ["workspace_id"], unique=False)
    op.create_table(
        "ai_operations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("kind", OPERATION_KIND, nullable=False),
        sa.Column("status", OPERATION_STATUS, nullable=False),
        sa.Column("requested_by", sa.UUID(), nullable=True),
        sa.Column("source_id", sa.UUID(), nullable=True),
        sa.Column("skill", sa.String(length=80), nullable=False),
        sa.Column("skill_version", sa.String(length=64), nullable=True),
        sa.Column("provider", sa.String(length=40), nullable=True),
        sa.Column("model", sa.String(length=80), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("cache_read_tokens", sa.Integer(), nullable=True),
        sa.Column("cache_write_tokens", sa.Integer(), nullable=True),
        sa.Column("estimated_input_tokens", sa.Integer(), nullable=True),
        sa.Column("cost", sa.Numeric(precision=12, scale=6, asdecimal=False), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("result_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], name=op.f("fk_ai_operations_project_id_projects"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"], ["users.id"], name=op.f("fk_ai_operations_requested_by_users"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_ai_operations_source_id_sources"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_ai_operations_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_operations")),
    )
    op.create_index(op.f("ix_ai_operations_project_id"), "ai_operations", ["project_id"], unique=False)
    op.create_index(op.f("ix_ai_operations_source_id"), "ai_operations", ["source_id"], unique=False)
    op.create_index("ix_ai_operations_status_created", "ai_operations", ["status", "created_at"], unique=False)
    op.create_index(op.f("ix_ai_operations_workspace_id"), "ai_operations", ["workspace_id"], unique=False)
    op.create_table(
        "source_fragments",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("source_id", sa.UUID(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(length=200), nullable=True),
        sa.Column("start_ms", sa.Integer(), nullable=True),
        sa.Column("end_ms", sa.Integer(), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_source_fragments_source_id_sources"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_fragments")),
        sa.UniqueConstraint("source_id", "seq", name=op.f("uq_source_fragments_source_id_seq")),
    )
    op.create_index(op.f("ix_source_fragments_source_id"), "source_fragments", ["source_id"], unique=False)
    op.create_table(
        "proposals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("operation_id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("source_id", sa.UUID(), nullable=True),
        sa.Column("ref", sa.String(length=20), nullable=False),
        sa.Column("kind", PROPOSAL_KIND, nullable=False),
        sa.Column("artifact_type", ARTIFACT_TYPE, nullable=True),
        sa.Column("target_artifact_id", sa.UUID(), nullable=True),
        sa.Column("target_version", sa.Integer(), nullable=True),
        sa.Column("story_ref", sa.String(length=40), nullable=True),
        sa.Column("step_id", sa.UUID(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("citations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("status", PROPOSAL_STATUS, nullable=False),
        sa.Column("decided_by", sa.UUID(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_note", sa.String(length=500), nullable=True),
        sa.Column("result_artifact_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["decided_by"], ["users.id"], name=op.f("fk_proposals_decided_by_users"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["operation_id"],
            ["ai_operations.id"],
            name=op.f("fk_proposals_operation_id_ai_operations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.id"], name=op.f("fk_proposals_project_id_projects"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["result_artifact_id"],
            ["artifacts.id"],
            name=op.f("fk_proposals_result_artifact_id_artifacts"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_proposals_source_id_sources"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["step_id"], ["process_steps.id"], name=op.f("fk_proposals_step_id_process_steps"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["target_artifact_id"],
            ["artifacts.id"],
            name=op.f("fk_proposals_target_artifact_id_artifacts"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"], ["workspaces.id"], name=op.f("fk_proposals_workspace_id_workspaces"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proposals")),
    )
    op.create_index(op.f("ix_proposals_operation_id"), "proposals", ["operation_id"], unique=False)
    op.create_index("ix_proposals_project_status", "proposals", ["project_id", "status"], unique=False)
    op.create_index(op.f("ix_proposals_source_id"), "proposals", ["source_id"], unique=False)
    op.create_index(op.f("ix_proposals_workspace_id"), "proposals", ["workspace_id"], unique=False)
    op.add_column("artifact_versions", sa.Column("proposal_id", sa.UUID(), nullable=True))
    op.create_index(op.f("ix_artifact_versions_proposal_id"), "artifact_versions", ["proposal_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_artifact_versions_proposal_id_proposals"),
        "artifact_versions",
        "proposals",
        ["proposal_id"],
        ["id"],
        ondelete="SET NULL",
        use_alter=True,
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_artifact_versions_proposal_id_proposals"), "artifact_versions", type_="foreignkey")
    op.drop_index(op.f("ix_artifact_versions_proposal_id"), table_name="artifact_versions")
    op.drop_column("artifact_versions", "proposal_id")
    op.drop_index(op.f("ix_proposals_workspace_id"), table_name="proposals")
    op.drop_index(op.f("ix_proposals_source_id"), table_name="proposals")
    op.drop_index("ix_proposals_project_status", table_name="proposals")
    op.drop_index(op.f("ix_proposals_operation_id"), table_name="proposals")
    op.drop_table("proposals")
    op.drop_index(op.f("ix_source_fragments_source_id"), table_name="source_fragments")
    op.drop_table("source_fragments")
    op.drop_index(op.f("ix_ai_operations_workspace_id"), table_name="ai_operations")
    op.drop_index("ix_ai_operations_status_created", table_name="ai_operations")
    op.drop_index(op.f("ix_ai_operations_source_id"), table_name="ai_operations")
    op.drop_index(op.f("ix_ai_operations_project_id"), table_name="ai_operations")
    op.drop_table("ai_operations")
    op.drop_index(op.f("ix_sources_workspace_id"), table_name="sources")
    op.drop_index(op.f("ix_sources_project_id"), table_name="sources")
    op.drop_table("sources")
    for enum in reversed(NEW_ENUMS):
        enum.drop(op.get_bind(), checkfirst=True)
