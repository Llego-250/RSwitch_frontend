"""Document rules, upload checks, automatic incidents and webhook outbox"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

FILE_TABLES = ("compliancedocument", "submission")


def upgrade() -> None:
    with op.batch_alter_table("requireddocumenttype") as batch:
        batch.add_column(sa.Column("institution_types", sa.JSON(), nullable=False, server_default="[]"))
        batch.add_column(sa.Column("is_critical", sa.Boolean(), nullable=False, server_default=sa.false()))
    for table in FILE_TABLES:
        with op.batch_alter_table(table) as batch:
            batch.add_column(sa.Column("uploaded_by_id", sa.Integer(), nullable=True))
            batch.add_column(sa.Column("checksum_sha256", sa.String(), nullable=False, server_default=""))
            batch.add_column(sa.Column("pii_findings", sa.JSON(), nullable=False, server_default="{}"))
            batch.create_foreign_key(f"fk_{table}_uploaded_by_id_user", "user", ["uploaded_by_id"], ["id"])
    op.add_column("compliancedocument", sa.Column("pii_scan", sa.String(), nullable=False, server_default=""))
    with op.batch_alter_table("issue") as batch:
        batch.add_column(sa.Column("source_document_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_issue_source_document_id", "compliancedocument", ["source_document_id"], ["id"])
        batch.create_unique_constraint("uq_issue_source_document_id", ["source_document_id"])
    op.create_table(
        "webhookdelivery",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(), nullable=False),
        sa.Column("event", sa.String(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=True),
        sa.Column("error", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("delivered_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_webhookdelivery_event", "webhookdelivery", ["event"])
    op.create_index("ix_webhookdelivery_status", "webhookdelivery", ["status"])


def downgrade() -> None:
    op.drop_table("webhookdelivery")
    with op.batch_alter_table("issue") as batch:
        batch.drop_constraint("uq_issue_source_document_id", type_="unique")
        batch.drop_constraint("fk_issue_source_document_id", type_="foreignkey")
        batch.drop_column("source_document_id")
    op.drop_column("compliancedocument", "pii_scan")
    for table in FILE_TABLES:
        with op.batch_alter_table(table) as batch:
            batch.drop_constraint(f"fk_{table}_uploaded_by_id_user", type_="foreignkey")
            for column in ("pii_findings", "checksum_sha256", "uploaded_by_id"):
                batch.drop_column(column)
    with op.batch_alter_table("requireddocumenttype") as batch:
        batch.drop_column("is_critical")
        batch.drop_column("institution_types")
