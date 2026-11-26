"""Add stop-processing rules and durable explicit historical rule plans."""
from alembic import op
import sqlalchemy as sa
revision='035_rule_runs'
down_revision='034_password_change_required'
branch_labels=None
depends_on=None


def upgrade():
    op.create_index('ix_messages_rule_scan','messages',['mailbox_id','direction','id'])
    op.add_column('assignment_rules',sa.Column('stop_processing',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_table('rule_runs',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('mailbox_id',sa.String(36),sa.ForeignKey('mailboxes.id',ondelete='CASCADE'),nullable=False),
        sa.Column('actor_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),
        sa.Column('rule_id',sa.String(36),nullable=False),sa.Column('rule_name',sa.String(120),nullable=False),sa.Column('rule_digest',sa.String(64),nullable=False),
        sa.Column('include_processed',sa.Boolean(),nullable=False),sa.Column('status',sa.String(16),nullable=False),
        sa.Column('cursor',sa.String(36),nullable=False),
        *[sa.Column(k,sa.Integer(),nullable=False) for k in ('scanned','matched','changed','skipped')],
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
    for k in ('mailbox_id','actor_id','status'):op.create_index('ix_rule_runs_'+k,'rule_runs',[k])
    op.create_index('ix_rule_runs_box_status','rule_runs',['mailbox_id','status'])
    op.create_table('rule_run_items',sa.Column('run_id',sa.String(36),sa.ForeignKey('rule_runs.id',ondelete='CASCADE'),primary_key=True),sa.Column('message_id',sa.String(36),primary_key=True),sa.Column('snapshot',sa.String(64),nullable=False))


def downgrade():
    raise RuntimeError('Restore a coherent pre-upgrade backup; no automatic downgrade')
