"""Distinct external archive source, mapped folders and automatic labels.

Revision ID: 013_imap_sources_archive
Revises: 012_email_preferences_quota_jobs
"""
from alembic import op
import sqlalchemy as sa

revision = '013_imap_sources_archive'
down_revision = '012_email_preferences_quota_jobs'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('mailbox_folders', sa.Column('label_id', sa.String(36), nullable=True))
    if op.get_bind().dialect.name != 'sqlite':
        op.create_foreign_key('fk_mailbox_folders_label_id', 'mailbox_folders', 'labels', ['label_id'], ['id'], ondelete='SET NULL')
    op.create_table('mailbox_archives',
        sa.Column('mailbox_id', sa.String(36), sa.ForeignKey('mailboxes.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('imap_host', sa.String(253), nullable=False),
        sa.Column('imap_port', sa.Integer(), nullable=False, server_default='993'),
        sa.Column('imap_security', sa.String(12), nullable=False, server_default='ssl'),
        sa.Column('imap_username', sa.String(254), nullable=False),
        sa.Column('imap_password_encrypted', sa.Text(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('last_error', sa.String(100)),
        sa.Column('last_sync_at', sa.DateTime(timezone=True)),
    )
    op.create_table('mailbox_archive_folders',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('mailbox_id', sa.String(36), sa.ForeignKey('mailbox_archives.mailbox_id', ondelete='CASCADE'), nullable=False),
        sa.Column('remote_name', sa.String(250), nullable=False),
        sa.Column('kind', sa.String(12), nullable=False, server_default='inbound'),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('uidvalidity', sa.String(64)),
        sa.Column('next_uid', sa.BigInteger(), nullable=False, server_default='1'),
        sa.Column('initial_sync_policy', sa.String(16), nullable=False, server_default='all'),
        sa.Column('initial_sync_cutoff_date', sa.Date()),
        sa.Column('initial_snapshot_uidvalidity', sa.String(64)),
        sa.Column('initial_snapshot_max_uid', sa.BigInteger()),
        sa.Column('initial_sync_completed_at', sa.DateTime(timezone=True)),
        sa.Column('imported_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_sync_at', sa.DateTime(timezone=True)),
        sa.Column('last_error', sa.String(100)),
        sa.Column('label_id', sa.String(36), sa.ForeignKey('labels.id', ondelete='SET NULL')),
        sa.UniqueConstraint('mailbox_id', 'remote_name'))
    op.create_index('ix_mailbox_archive_folders_mailbox_id', 'mailbox_archive_folders', ['mailbox_id'])
    op.create_table('message_archive_locations',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('message_id', sa.String(36), sa.ForeignKey('messages.id', ondelete='CASCADE'), nullable=False),
        sa.Column('folder_id', sa.String(36), sa.ForeignKey('mailbox_archive_folders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('uidvalidity', sa.String(64), nullable=False),
        sa.Column('imap_uid', sa.BigInteger(), nullable=False),
        sa.UniqueConstraint('folder_id', 'uidvalidity', 'imap_uid'))
    op.create_index('ix_message_archive_locations_message_id', 'message_archive_locations', ['message_id'])
    op.create_index('ix_message_archive_locations_folder_id', 'message_archive_locations', ['folder_id'])
    # Existing mailbox_folders.kind='archive' rows stay unchanged: the application
    # interprets them as main-account incoming subfolders, not external archives.
    # No legacy UID/cursor/message/EML is migrated, deleted or reclassified.


def downgrade():
    raise RuntimeError('Ripristinare backup coerente PostgreSQL+EML; downgrade automatico vietato')
