"""Add PEC operations, receipts, scoped integrations, and workflow data.

Revision ID: 002_operational_workflow
Revises: 001_initial
Data-preserving upgrade: existing messages, sessions, mailboxes, grants are untouched.
"""
from alembic import op
import sqlalchemy as sa

revision = '002_operational_workflow'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def uuid():
    return sa.Column('id', sa.String(36), primary_key=True)


def fk(field, ref, nullable=False, ondelete='CASCADE'):
    return sa.Column(field, sa.String(36), sa.ForeignKey(ref, ondelete=ondelete), nullable=nullable)


def upgrade():
    op.create_table('contacts', uuid(), fk('owner_id', 'users.id'),
                    sa.Column('name', sa.String(160), nullable=False),
                    sa.Column('email', sa.String(254), nullable=False),
                    sa.Column('company', sa.String(160), nullable=False),
                    sa.Column('phone', sa.String(60), nullable=False),
                    sa.Column('notes', sa.String(1000), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint('owner_id', 'email'))
    op.create_index('ix_contacts_owner_id', 'contacts', ['owner_id'])

    op.create_table('drafts', uuid(), fk('owner_id', 'users.id'), fk('mailbox_id', 'mailboxes.id'),
                    sa.Column('recipients', sa.JSON(), nullable=False),
                    sa.Column('cc', sa.JSON(), nullable=False),
                    sa.Column('bcc', sa.JSON(), nullable=False),
                    sa.Column('subject', sa.Text(), nullable=False),
                    sa.Column('body_text', sa.Text(), nullable=False),
                    sa.Column('in_reply_to', sa.String(998)),
                    sa.Column('status', sa.String(20), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_drafts_owner_id', 'drafts', ['owner_id'])
    op.create_index('ix_drafts_mailbox_id', 'drafts', ['mailbox_id'])
    op.create_table('draft_attachments', uuid(), fk('draft_id', 'drafts.id'),
                    sa.Column('filename', sa.String(255), nullable=False),
                    sa.Column('content_type', sa.String(150), nullable=False),
                    sa.Column('size_bytes', sa.Integer(), nullable=False),
                    sa.Column('stored_path', sa.Text(), nullable=False))
    op.create_index('ix_draft_attachments_draft_id', 'draft_attachments', ['draft_id'])

    op.create_table('labels', uuid(), fk('mailbox_id', 'mailboxes.id'),
                    sa.Column('name', sa.String(80), nullable=False),
                    sa.Column('color', sa.String(7), nullable=False),
                    fk('created_by_id', 'users.id', nullable=True, ondelete='SET NULL'),
                    sa.UniqueConstraint('mailbox_id', 'name'))
    op.create_index('ix_labels_mailbox_id', 'labels', ['mailbox_id'])
    op.create_table('message_labels', uuid(), fk('message_id', 'messages.id'),
                    fk('label_id', 'labels.id'), sa.UniqueConstraint('message_id', 'label_id'))
    op.create_index('ix_message_labels_message_id', 'message_labels', ['message_id'])
    op.create_index('ix_message_labels_label_id', 'message_labels', ['label_id'])

    op.create_table('assignment_rules', uuid(), fk('mailbox_id', 'mailboxes.id'),
                    sa.Column('name', sa.String(120), nullable=False),
                    sa.Column('active', sa.Boolean(), nullable=False),
                    sa.Column('priority', sa.Integer(), nullable=False),
                    sa.Column('match_field', sa.String(24), nullable=False),
                    sa.Column('match_text', sa.String(250), nullable=False),
                    fk('assign_user_id', 'users.id', nullable=True, ondelete='SET NULL'),
                    sa.Column('state', sa.String(20)),
                    fk('label_id', 'labels.id', nullable=True, ondelete='SET NULL'),
                    fk('created_by_id', 'users.id', nullable=True, ondelete='SET NULL'))
    op.create_index('ix_assignment_rules_mailbox_id', 'assignment_rules', ['mailbox_id'])

    op.create_table('pec_receipts', uuid(), fk('receipt_message_id', 'messages.id'),
                    fk('outbound_message_id', 'messages.id', nullable=True, ondelete='SET NULL'),
                    sa.Column('receipt_type', sa.String(40), nullable=False),
                    sa.Column('original_message_id', sa.String(998)),
                    sa.Column('recipient', sa.String(254)),
                    sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint('receipt_message_id'))
    op.create_index('ix_pec_receipts_receipt_message_id', 'pec_receipts', ['receipt_message_id'])
    op.create_index('ix_pec_receipts_outbound_message_id', 'pec_receipts', ['outbound_message_id'])

    op.create_table('api_tokens', uuid(),
                    sa.Column('label', sa.String(120), nullable=False),
                    sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
                    sa.Column('mailbox_ids', sa.JSON(), nullable=False),
                    sa.Column('scopes', sa.JSON(), nullable=False),
                    fk('created_by_id', 'users.id', nullable=True, ondelete='SET NULL'),
                    sa.Column('expires_at', sa.DateTime(timezone=True)),
                    sa.Column('revoked_at', sa.DateTime(timezone=True)),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))


def downgrade():
    # IMPORTANT: destructive; NEVER use as a production rollback without a matching backup.
    for name in ('api_tokens', 'pec_receipts', 'assignment_rules', 'message_labels',
                 'labels', 'draft_attachments', 'drafts', 'contacts'):
        op.drop_table(name)
