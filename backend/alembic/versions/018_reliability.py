"""Add bounded PostgreSQL search, pagination indexes, audit seals and worker health."""
from alembic import op
import sqlalchemy as sa
revision='018_reliability'
down_revision='017_integrations_campaigns'
branch_labels=None
depends_on=None


def upgrade():
    # Normal transactional index creation intentionally requires an offline clone
    # benchmark / maintenance window; do not silently run on a busy live DB.
    if op.get_bind().dialect.name=='postgresql':
        op.execute("SET LOCAL lock_timeout = '5s'")
    op.add_column('audit_events',sa.Column('integrity_digest',sa.String(64),nullable=True))
    op.create_table('worker_health',sa.Column('id',sa.Integer,primary_key=True),sa.Column('started_at',sa.DateTime(timezone=True),nullable=True),sa.Column('finished_at',sa.DateTime(timezone=True),nullable=True),sa.Column('duration_ms',sa.Integer,nullable=True),sa.Column('errors',sa.Integer,nullable=False,server_default='0'))
    for name,table,columns in [
        ('ix_messages_direction_page','messages',['direction','received_at','id']),
        ('ix_messages_mailbox_direction_page','messages',['mailbox_id','direction','received_at','id']),
        ('ix_messages_mailbox_state_page','messages',['mailbox_id','direction','workflow_state','received_at','id']),
        ('ix_messages_mailbox_delivery_page','messages',['mailbox_id','direction','delivery_status','received_at','id']),
        ('ix_audit_mailbox_page','audit_events',['mailbox_id','at','id']),
        ('ix_audit_message_page','audit_events',['message_id','at','id']),
        ('ix_receipts_unlinked_page','pec_receipts',['outbound_message_id','id'])]:
        op.create_index(name,table,columns)
    if op.get_bind().dialect.name=='postgresql':
        op.execute("CREATE INDEX ix_messages_word_search ON messages USING gin (to_tsvector('simple'::regconfig, left(coalesce(subject, ''), 4096) || ' ' || left(coalesce(sender, ''), 1024) || ' ' || left(coalesce(CAST(recipients AS text), ''), 4096) || ' ' || left(coalesce(body_text, ''), 32768)))")


def downgrade():
    raise RuntimeError('Restore a coherent pre-upgrade DB and EML backup; never automatically replay PEC.')
