"""Hash-chain the audit log and seal the events already recorded"""

import sqlalchemy as sa
from alembic import op

from app.core.audit_chain import GENESIS_HASH, HASHED_FIELDS, event_digest

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

BATCH = 1_000


def _seal_existing() -> None:
    connection = op.get_bind()
    events = sa.table(
        "auditevent", sa.column("id", sa.Integer), sa.column("timestamp", sa.DateTime),
        *(sa.column(name, sa.String) for name in HASHED_FIELDS if name != "timestamp"),
        sa.column("prev_hash", sa.String), sa.column("event_hash", sa.String),
    )
    seal = events.update().where(events.c.id == sa.bindparam("row_id")).values(
        prev_hash=sa.bindparam("new_prev"), event_hash=sa.bindparam("new_hash"))
    head, last_id = GENESIS_HASH, 0
    while rows := connection.execute(
        sa.select(events).where(events.c.id > last_id).order_by(events.c.id).limit(BATCH)
    ).mappings().all():
        updates = []
        for row in rows:
            digest = event_digest(row, head)
            updates.append({"row_id": row["id"], "new_prev": head, "new_hash": digest})
            head, last_id = digest, row["id"]
        connection.execute(seal, updates)


def upgrade() -> None:
    op.add_column("auditevent", sa.Column("prev_hash", sa.String(), nullable=False, server_default=""))
    op.add_column("auditevent", sa.Column("event_hash", sa.String(), nullable=False, server_default=""))
    _seal_existing()


def downgrade() -> None:
    with op.batch_alter_table("auditevent") as batch:
        batch.drop_column("event_hash")
        batch.drop_column("prev_hash")
