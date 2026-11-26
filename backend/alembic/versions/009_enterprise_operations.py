"""IMAP folder cursors, multi-assignees and system notifications.
Revision ID: 009_enterprise_ops
Revises: 008_ldap_schedule
"""
from alembic import op
import sqlalchemy as sa
revision = '009_enterprise_ops'
down_revision = '008_ldap_schedule'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('mailbox_folders',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('mailbox_id',sa.String(36),sa.ForeignKey('mailboxes.id',ondelete='CASCADE'),nullable=False),
        sa.Column('remote_name',sa.String(250),nullable=False),
        sa.Column('kind',sa.String(12),nullable=False),
        sa.Column('enabled',sa.Boolean(),nullable=False,server_default=sa.false()),
        sa.Column('uidvalidity',sa.String(64)),
        sa.Column('next_uid',sa.BigInteger(),nullable=False,server_default='1'),
        sa.Column('initial_sync_policy',sa.String(16),nullable=False,server_default='none'),
        sa.Column('initial_sync_cutoff_date',sa.Date()),
        sa.Column('initial_snapshot_uidvalidity',sa.String(64)),
        sa.Column('initial_snapshot_max_uid',sa.BigInteger()),
        sa.Column('initial_sync_completed_at',sa.DateTime(timezone=True)),
        sa.Column('imported_count',sa.Integer(),nullable=False,server_default='0'),
        sa.Column('last_sync_at',sa.DateTime(timezone=True)),
        sa.Column('last_error',sa.String(100)),
        sa.UniqueConstraint('mailbox_id','remote_name'))
    op.create_index('ix_mailbox_folders_mailbox_id','mailbox_folders',['mailbox_id'])
    op.add_column('messages',sa.Column('eml_sha256',sa.String(64)))
    op.create_index('ix_messages_eml_sha256','messages',['eml_sha256'])
    op.create_table('message_imap_locations',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('message_id',sa.String(36),sa.ForeignKey('messages.id',ondelete='CASCADE'),nullable=False),
        sa.Column('folder_id',sa.String(36),sa.ForeignKey('mailbox_folders.id',ondelete='CASCADE'),nullable=False),
        sa.Column('uidvalidity',sa.String(64),nullable=False),
        sa.Column('imap_uid',sa.BigInteger(),nullable=False),
        sa.UniqueConstraint('folder_id','uidvalidity','imap_uid'))
    op.create_index('ix_message_imap_locations_message_id','message_imap_locations',['message_id'])
    op.create_index('ix_message_imap_locations_folder_id','message_imap_locations',['folder_id'])
    for table,target,column in [('message_assignees','users','user_id'),('message_group_assignees','access_groups','group_id')]:
        op.create_table(table,sa.Column('id',sa.String(36),primary_key=True),
          sa.Column('message_id',sa.String(36),sa.ForeignKey('messages.id',ondelete='CASCADE'),nullable=False),
          sa.Column(column,sa.String(36),sa.ForeignKey(target+'.id',ondelete='CASCADE'),nullable=False),
          sa.UniqueConstraint('message_id',column))
        op.create_index('ix_'+table+'_message_id',table,['message_id'])
        op.create_index('ix_'+table+'_'+column,table,[column])
    for column,typ,default in [('disable_missing_users',sa.Boolean(),sa.false()),('nested_groups_enabled',sa.Boolean(),sa.false()),
                               ('min_sync_users',sa.Integer(),'1'),('max_deletion_percent',sa.Integer(),'20')]:
        op.add_column('ldap_configuration',sa.Column(column,typ,nullable=False,server_default=default))
    op.add_column('ldap_configuration',sa.Column('last_sync_user_count',sa.Integer()))
    op.add_column('assignment_rules',sa.Column('assign_group_id',sa.String(36)))
    # SQLite cannot ALTER constraints in place; preserve FK in PostgreSQL,
    # with SQLite remaining a limited migration rehearsal only.
    if op.get_bind().dialect.name != 'sqlite':
        op.create_foreign_key('fk_assignment_rules_group', 'assignment_rules',
                              'access_groups', ['assign_group_id'], ['id'], ondelete='SET NULL')
    op.create_table('system_mail_settings',
      sa.Column('id',sa.Integer(),primary_key=True),
      sa.Column('enabled',sa.Boolean(),nullable=False,server_default=sa.false()),
      sa.Column('host',sa.String(253),nullable=False,server_default=''),
      sa.Column('port',sa.Integer(),nullable=False,server_default='465'),
      sa.Column('security',sa.String(12),nullable=False,server_default='ssl'),
      sa.Column('username',sa.String(254),nullable=False,server_default=''),
      sa.Column('password_encrypted',sa.Text()),
      sa.Column('from_address',sa.String(254),nullable=False,server_default=''),
      sa.Column('send_new_mail',sa.Boolean(),nullable=False,server_default=sa.false()),
      sa.Column('send_sync_errors',sa.Boolean(),nullable=False,server_default=sa.false()),
      sa.Column('send_quota_alerts',sa.Boolean(),nullable=False,server_default=sa.false()),
      sa.Column('quota_threshold_percent',sa.Integer(),nullable=False,server_default='90'))
    op.create_table('email_outbox',
      sa.Column('id',sa.String(36),primary_key=True),
      sa.Column('dedupe_key',sa.String(180),nullable=False,unique=True),
      sa.Column('to_address',sa.String(254),nullable=False),
      sa.Column('subject',sa.String(200),nullable=False),
      sa.Column('body',sa.Text(),nullable=False),
      sa.Column('kind',sa.String(24),nullable=False),
      sa.Column('status',sa.String(20),nullable=False,server_default='pending'),
      sa.Column('created_at',sa.DateTime(timezone=True)),
      sa.Column('attempted_at',sa.DateTime(timezone=True)),
      sa.Column('error_type',sa.String(100)))
    op.create_table('mailbox_quota_snapshots',
      sa.Column('mailbox_id',sa.String(36),sa.ForeignKey('mailboxes.id',ondelete='CASCADE'),primary_key=True),
      sa.Column('used_kib',sa.BigInteger()),sa.Column('limit_kib',sa.BigInteger()),
      sa.Column('percent',sa.Float()),sa.Column('checked_at',sa.DateTime(timezone=True)),
      sa.Column('supported',sa.Boolean(),nullable=False,server_default=sa.false()),
      sa.Column('alerted_at',sa.DateTime(timezone=True)))

def downgrade():
    raise RuntimeError('Ripristinare il backup coerente PostgreSQL+EML e le immagini precedenti')
