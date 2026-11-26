"""Add log policy, durable forwarding, authenticated expiry and notification index."""
from alembic import op
import sqlalchemy as sa
revision='022_log_policy'
down_revision='021_client_ip'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('log_policy',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('retention_days',sa.Integer(),nullable=False),sa.Column('enabled',sa.Boolean(),nullable=False),sa.Column('host',sa.String(253),nullable=False),sa.Column('port',sa.Integer(),nullable=False),sa.Column('transport',sa.String(8),nullable=False),sa.Column('last_check_at',sa.DateTime(timezone=True)),sa.Column('last_sent_at',sa.DateTime(timezone=True)),sa.Column('last_error',sa.String(100)),sa.Column('last_prune_at',sa.DateTime(timezone=True)),sa.Column('last_pruned',sa.Integer(),nullable=False),sa.Column('retention_error',sa.String(100)))
    op.execute(sa.text("INSERT INTO log_policy (id,retention_days,enabled,host,port,transport,last_pruned) VALUES (1,0,false,'',6514,'tls',0)"))
    op.create_table('audit_forward',sa.Column('event_id',sa.String(36),sa.ForeignKey('audit_events.id',ondelete='CASCADE'),primary_key=True),sa.Column('queued_at',sa.DateTime(timezone=True),nullable=False),sa.Column('destination',sa.String(280),nullable=False),sa.Column('sent_at',sa.DateTime(timezone=True)))
    op.create_index('ix_audit_forward_pending','audit_forward',['sent_at','queued_at','event_id'])
    op.create_table('audit_expiry',sa.Column('event_id',sa.String(36),primary_key=True),sa.Column('event_at',sa.DateTime(timezone=True),nullable=False),sa.Column('expired_at',sa.DateTime(timezone=True),nullable=False),sa.Column('original_digest',sa.String(64)),sa.Column('actual_digest',sa.String(64),nullable=False),sa.Column('retention_days',sa.Integer(),nullable=False),sa.Column('signature',sa.String(64),nullable=False))
    op.create_index('ix_audit_expiry_event_at','audit_expiry',['event_at'])
    op.create_index('ix_notification_user_visible_page','notifications',['user_id','in_app_visible','created_at','id'])

def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
