"""Persistent rule progress and outcomes; no changes to existing PEC data."""
from alembic import op
import sqlalchemy as sa
revision='036_rule_run_reports'
down_revision='035_rule_runs'
branch_labels=None
depends_on=None


def upgrade():
    op.add_column('rule_runs',sa.Column('total',sa.Integer(),nullable=True))
    op.add_column('rule_runs',sa.Column('confirmed_at',sa.DateTime(timezone=True),nullable=True))
    op.add_column('rule_runs',sa.Column('failed_count',sa.Integer(),nullable=False,server_default='0'))
    op.add_column('rule_runs',sa.Column('error_code',sa.String(40),nullable=True))
    op.create_table('rule_run_results',
        sa.Column('run_id',sa.String(36),sa.ForeignKey('rule_runs.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('message_id',sa.String(36),primary_key=True),
        sa.Column('outcome',sa.String(16),nullable=False),
        sa.Column('reason',sa.String(40),nullable=False))


def downgrade():
    raise RuntimeError('Restore a coherent pre-upgrade backup; no automatic downgrade')
