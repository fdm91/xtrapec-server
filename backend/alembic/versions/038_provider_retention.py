"""Add durable IMAP provider policy and journal; all existing mailboxes remain off."""
from alembic import op
import sqlalchemy as sa

revision = '038_provider_retention'
down_revision = '037_mobile_push'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('provider_retention_policies',
        sa.Column('mailbox_id', sa.String(36), sa.ForeignKey('mailboxes.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('days', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('generation', sa.BigInteger(), nullable=False, server_default='1'),
        sa.Column('provider_fingerprint', sa.String(64), nullable=False),
        sa.Column('actor_id', sa.String(36), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('days BETWEEN 0 AND 36500', name='ck_provider_policy_days'),
        sa.CheckConstraint('generation >= 1', name='ck_provider_policy_generation'))
    op.create_table('provider_retention_locations',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('mailbox_id', sa.String(36), sa.ForeignKey('mailboxes.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('message_id', sa.String(36), sa.ForeignKey('messages.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('source_key', sa.String(36), nullable=False),
        sa.Column('folder', sa.String(250), nullable=False),
        sa.Column('provider_fingerprint', sa.String(64), nullable=False),
        sa.Column('validity', sa.BigInteger(), nullable=False),
        sa.Column('uid', sa.BigInteger(), nullable=False),
        sa.Column('size', sa.BigInteger(), nullable=False),
        sa.Column('digest', sa.String(64), nullable=False),
        sa.Column('state', sa.String(20), nullable=False),
        sa.Column('generation', sa.BigInteger(), nullable=False),
        sa.Column('actor_id', sa.String(36), nullable=False),
        sa.Column('session_id', sa.String(36)),
        sa.Column('proof', sa.JSON(none_as_null=True)),
        sa.Column('append_uidnext', sa.BigInteger()),
        sa.Column('restored_uid', sa.BigInteger()),
        sa.Column('error_code', sa.String(80)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('mailbox_id', 'source_key', 'validity', 'uid', name='uq_provider_source'),
        sa.UniqueConstraint('mailbox_id', 'source_key', 'validity', 'restored_uid', name='uq_provider_restored_uid'),
        sa.CheckConstraint('validity BETWEEN 1 AND 4294967295 AND uid BETWEEN 1 AND 4294967295', name='ck_provider_source_uid'),
        sa.CheckConstraint('size > 0 AND generation >= 1', name='ck_provider_source_size'),
        sa.CheckConstraint("state IN ('delete_queued','delete_blocked','delete_cancelled','delete_attempted','delete_uncertain','deleted','restore_queued','append_attempted','append_uncertain','restored')", name='ck_provider_source_state'),
        sa.CheckConstraint("(state IN ('delete_queued','delete_blocked','delete_cancelled') AND proof IS NULL) OR (state NOT IN ('delete_queued','delete_blocked','delete_cancelled') AND proof IS NOT NULL)", name='ck_provider_source_proof'),
        sa.CheckConstraint("(state IN ('append_attempted','append_uncertain','restored') AND append_uidnext IS NOT NULL AND append_uidnext BETWEEN 1 AND 4294967295) OR (state NOT IN ('append_attempted','append_uncertain','restored') AND append_uidnext IS NULL)", name='ck_provider_append_boundary'),
        sa.CheckConstraint("(state = 'restored' AND restored_uid IS NOT NULL AND restored_uid BETWEEN append_uidnext AND 4294967295 AND restored_uid > uid) OR (state <> 'restored' AND restored_uid IS NULL)", name='ck_provider_restored_uid'))
    op.create_index('ix_provider_location_queue', 'provider_retention_locations', ['mailbox_id','state','created_at','id'])
    op.create_index('ix_provider_location_message', 'provider_retention_locations', ['message_id','mailbox_id'])


def downgrade():
    raise RuntimeError('Restore a coherent pre-upgrade backup and reconcile provider state; no automatic downgrade')
