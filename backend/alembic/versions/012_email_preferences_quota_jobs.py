"""Opt-in email controls, scoped outbox verification and IMAP quota refresh requests.

Revision ID: 012_email_preferences_quota_jobs
Revises: 011_bulk_access_ui
"""
from alembic import op
import sqlalchemy as sa

revision = '012_email_preferences_quota_jobs'
down_revision = '011_bulk_access_ui'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('user_email_preferences',
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('new_mail', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('assigned', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('sync_errors', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('quota_alerts', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_table('mailbox_email_preferences',
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('mailbox_id', sa.String(36), sa.ForeignKey('mailboxes.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('new_mail', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('assigned', sa.Boolean(), nullable=False, server_default=sa.true()))
    for col, reference in [('user_id', 'users.id'), ('mailbox_id', 'mailboxes.id'), ('message_id', 'messages.id')]:
        op.add_column('email_outbox', sa.Column(col, sa.String(36), nullable=True))
        if op.get_bind().dialect.name != 'sqlite':
            op.create_foreign_key('fk_email_outbox_' + col, 'email_outbox', reference.split('.')[0], [col], [reference.split('.')[1]], ondelete='SET NULL')
    op.create_index('ix_email_outbox_user_id', 'email_outbox', ['user_id'])
    op.create_index('ix_email_outbox_mailbox_id', 'email_outbox', ['mailbox_id'])
    op.add_column('notifications', sa.Column('in_app_visible', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column('mailbox_quota_snapshots', sa.Column('refresh_requested_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('mailbox_quota_snapshots', sa.Column('refresh_status', sa.String(20), nullable=False, server_default='never'))
    op.add_column('mailbox_quota_snapshots', sa.Column('error_type', sa.String(100), nullable=True))


def downgrade():
    raise RuntimeError('Restore only: schema rollback requires a tested coherent PostgreSQL + EML backup')
