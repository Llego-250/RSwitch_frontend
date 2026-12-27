"""Business and Board users become the read-only Management role"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

LEGACY_ROLES = ("compliance", "business", "board", "technical", "participant")


def _is_postgres() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    if _is_postgres():
        # A new enum value is unusable until its transaction commits.
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'management'")
    op.execute("UPDATE \"user\" SET role = 'management' WHERE CAST(role AS VARCHAR) IN ('business', 'board')")


def downgrade() -> None:
    op.execute("UPDATE \"user\" SET role = 'business' WHERE CAST(role AS VARCHAR) = 'management'")
    if _is_postgres():
        op.execute("ALTER TYPE userrole RENAME TO userrole_old")
        sa.Enum(*LEGACY_ROLES, name="userrole").create(op.get_bind())
        op.execute('ALTER TABLE "user" ALTER COLUMN role TYPE userrole USING role::text::userrole')
        op.execute("DROP TYPE userrole_old")
