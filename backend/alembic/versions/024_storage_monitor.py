"""Add durable host storage alert transition state (no PEC changes)."""
from alembic import op
import sqlalchemy as sa
revision = '024_storage_monitor'
down_revision = '023_backups'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('storage_alert_state',
                    sa.Column('filesystem_key', sa.String(100), primary_key=True),
                    sa.Column('severity', sa.String(12), nullable=False),
                    sa.Column('sample_at', sa.DateTime(timezone=True), nullable=False))


def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
