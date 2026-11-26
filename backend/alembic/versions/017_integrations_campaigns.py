"""Add scheduled bulk campaigns, isolated attachments, shared contacts and Graph settings."""
from alembic import op
import sqlalchemy as sa
revision = '017_integrations_campaigns'
down_revision = '016_theme_thread'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('bulk_campaigns', sa.Column('scheduled_at',sa.DateTime(timezone=True),nullable=True))
    op.create_table('bulk_attachments',sa.Column('id',sa.String(36),primary_key=True),sa.Column('campaign_id',sa.String(36),sa.ForeignKey('bulk_campaigns.id',ondelete='CASCADE'),nullable=False),sa.Column('recipient_email',sa.String(254)),sa.Column('filename',sa.String(200),nullable=False),sa.Column('content_type',sa.String(150),nullable=False),sa.Column('content',sa.LargeBinary,nullable=False))
    op.create_index('ix_bulk_attachments_campaign_id','bulk_attachments',['campaign_id'])
    op.create_table('shared_contacts',sa.Column('id',sa.String(36),primary_key=True),sa.Column('name',sa.String(160),nullable=False),sa.Column('email',sa.String(254),nullable=False,unique=True),sa.Column('company',sa.String(160),nullable=False),sa.Column('phone',sa.String(60),nullable=False),sa.Column('notes',sa.String(1000),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('integration_settings',sa.Column('id',sa.Integer,primary_key=True),sa.Column('shared_contacts_enabled',sa.Boolean,nullable=False,server_default=sa.false()))
    for name,length,default in [('provider',12,'smtp'),('graph_tenant',36,''),('graph_client',36,'')]:
        op.add_column('system_mail_settings',sa.Column(name,sa.String(length),nullable=False,server_default=default))
    op.add_column('system_mail_settings',sa.Column('graph_secret_encrypted',sa.Text,nullable=True))

    op.add_column('integration_settings',sa.Column('push_enabled',sa.Boolean,nullable=False,server_default=sa.false()))
    op.add_column('integration_settings',sa.Column('push_contact',sa.String(254),nullable=False,server_default=''))
    op.add_column('integration_settings',sa.Column('vapid_private_encrypted',sa.Text,nullable=True))
    op.add_column('integration_settings',sa.Column('vapid_public',sa.String(120),nullable=True))
    op.create_table('browser_push_subscriptions',sa.Column('id',sa.String(36),primary_key=True),sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('session_id',sa.String(36),sa.ForeignKey('sessions.id',ondelete='CASCADE'),nullable=False),sa.Column('endpoint_hash',sa.String(64),nullable=False,unique=True),sa.Column('subscription_encrypted',sa.Text,nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_browser_push_subscriptions_user_id','browser_push_subscriptions',['user_id'])
    op.create_index('ix_browser_push_subscriptions_session_id','browser_push_subscriptions',['session_id'])
    op.create_table('browser_push_jobs',sa.Column('id',sa.String(36),primary_key=True),sa.Column('subscription_id',sa.String(36),sa.ForeignKey('browser_push_subscriptions.id',ondelete='CASCADE'),nullable=False),sa.Column('notification_id',sa.String(36),sa.ForeignKey('notifications.id',ondelete='CASCADE'),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.UniqueConstraint('subscription_id','notification_id'))
    op.create_index('ix_browser_push_jobs_queue','browser_push_jobs',['status','created_at'])


def downgrade():
    raise RuntimeError('Restore matching PostgreSQL and EML backups instead of dropping campaign data.')
