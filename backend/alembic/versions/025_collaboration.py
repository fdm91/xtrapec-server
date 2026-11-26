"""Additive reply policies, claim permission and response leases."""
from alembic import op
import sqlalchemy as sa
revision = '025_collaboration'
down_revision = '024_storage_monitor'
branch_labels = None
depends_on = None

def upgrade():
    for table in ('mailbox_roles','mailbox_grants','group_mailbox_grants'):
        for col in ('can_reply_only','can_claim_unassigned'):
            op.add_column(table,sa.Column(col,sa.Boolean(),nullable=False,server_default=sa.false()))
    for table in ('users','access_groups'):op.add_column(table,sa.Column('retired_at',sa.DateTime(timezone=True),nullable=True))
    for table in ('users','access_groups','mailboxes'):
        op.add_column(table,sa.Column('allow_bcc',sa.Boolean(),nullable=False,server_default=sa.true()))
    op.add_column('platform_extras',sa.Column('allow_personal_signatures',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_table('mail_signatures',sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE')),
        sa.Column('group_id',sa.String(36),sa.ForeignKey('access_groups.id',ondelete='CASCADE')),
        sa.Column('mailbox_id',sa.String(36),sa.ForeignKey('mailboxes.id',ondelete='CASCADE')),
        sa.Column('personal',sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column('name',sa.String(120),nullable=False),sa.Column('format',sa.String(8),nullable=False),sa.Column('body',sa.Text(),nullable=False),
        sa.CheckConstraint('(CASE WHEN user_id IS NULL THEN 0 ELSE 1 END + CASE WHEN group_id IS NULL THEN 0 ELSE 1 END + CASE WHEN mailbox_id IS NULL THEN 0 ELSE 1 END)=1',name='ck_signature_scope'),sa.CheckConstraint('NOT personal OR user_id IS NOT NULL',name='ck_signature_personal'))
    for col in ('user_id','group_id','mailbox_id'):op.create_index('ix_mail_signatures_'+col,'mail_signatures',[col])
    with op.batch_alter_table('drafts') as batch:
        batch.add_column(sa.Column('shared_group_id',sa.String(36),nullable=True))
        batch.create_foreign_key('fk_drafts_shared_group','access_groups',['shared_group_id'],['id'],ondelete='RESTRICT')
        batch.create_index('ix_drafts_shared_group_id',['shared_group_id'])
        batch.add_column(sa.Column('signature_id',sa.String(36),nullable=True))
        batch.create_foreign_key('fk_drafts_signature','mail_signatures',['signature_id'],['id'],ondelete='SET NULL')
        batch.create_index('ix_drafts_signature_id',['signature_id'])
        batch.add_column(sa.Column('reply_message_id',sa.String(36),nullable=True))
        batch.create_foreign_key('fk_drafts_reply_message','messages',['reply_message_id'],['id'],ondelete='SET NULL')
        batch.create_index('ix_drafts_reply_message_id',['reply_message_id'])
    op.create_table('message_reply_leases',
        sa.Column('message_id',sa.String(36),sa.ForeignKey('messages.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('session_id',sa.String(36),nullable=False),
        sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('token_hash',sa.String(64),nullable=False),
        sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('sending',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_index('ix_message_reply_leases_session_id','message_reply_leases',['session_id'])
    op.create_index('ix_message_reply_leases_user_id','message_reply_leases',['user_id'])
    op.add_column('messages',sa.Column('source_kind',sa.String(12),nullable=False,server_default='native'))
    op.create_table('pst_import_archives',sa.Column('sha256',sa.String(64),primary_key=True),sa.Column('mailbox_id',sa.String(36),nullable=False),sa.Column('manifest_sha256',sa.String(64),nullable=False),sa.Column('mapping_sha256',sa.String(64),nullable=False),sa.Column('completed',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_table('pst_import_items',sa.Column('archive_sha256',sa.String(64),sa.ForeignKey('pst_import_archives.sha256',ondelete='RESTRICT'),primary_key=True),sa.Column('entry_key',sa.String(64),primary_key=True),sa.Column('eml_sha256',sa.String(64),nullable=False),sa.Column('message_id',sa.String(36),nullable=False))
    # Reverse receipt lookup uses a bounded mailbox-scoped query by exact ID.
    op.create_index('ix_receipts_original_ref','pec_receipts',[sa.text('lower(original_message_id)')])

def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
