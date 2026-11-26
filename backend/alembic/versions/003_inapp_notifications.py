"""Add permission-scoped in-app notification inbox and per-user preferences.

Revision ID: 003_inapp_notifications
Revises: 002_operational_workflow
"""
from alembic import op
import sqlalchemy as sa

revision = '003_inapp_notifications'
down_revision = '002_operational_workflow'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('notify_new_mail', sa.Boolean(), nullable=False,
                                    server_default=sa.true()))
    op.add_column('users', sa.Column('notify_errors', sa.Boolean(), nullable=False,
                                    server_default=sa.true()))
    op.create_table('notifications',
                    sa.Column('id', sa.String(36), primary_key=True),
                    sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('mailbox_id', sa.String(36), sa.ForeignKey('mailboxes.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('message_id', sa.String(36), sa.ForeignKey('messages.id', ondelete='CASCADE')),
                    sa.Column('kind', sa.String(30), nullable=False),
                    sa.Column('title', sa.String(200), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('read_at', sa.DateTime(timezone=True)),
                    sa.UniqueConstraint('user_id', 'message_id', 'kind'))
    op.create_index('ix_notifications_user_id', 'notifications', ['user_id'])
    op.create_index('ix_notifications_mailbox_id', 'notifications', ['mailbox_id'])
    op.create_index('ix_notifications_message_id', 'notifications', ['message_id'])


def downgrade():
    # Destructive; use a matching database backup in production rather than downgrade.
    op.drop_table('notifications')
    op.drop_column('users', 'notify_errors')
    op.drop_column('users', 'notify_new_mail')
