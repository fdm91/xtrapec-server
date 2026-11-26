"""Add reusable scoped roles, optional directory profiles/cache and primary IMAP health."""
from alembic import op
import sqlalchemy as sa
revision='015_identity_roles_health'
down_revision='014_branding_settings'
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('mailbox_roles',sa.Column('id',sa.String(36),primary_key=True),sa.Column('name',sa.String(120),nullable=False,unique=True),*[sa.Column(k,sa.Boolean(),nullable=False) for k in ('can_read','can_send','can_manage','can_bulk_send','can_download','can_workflow')])
    role_table=sa.table('mailbox_roles',sa.column('id'),sa.column('name'),*[sa.column(k,sa.Boolean()) for k in ('can_read','can_send','can_manage','can_bulk_send','can_download','can_workflow')])
    op.bulk_insert(role_table,[
        dict(id='builtin-readonly',name='Read Only',can_read=True,can_send=False,can_manage=False,can_bulk_send=False,can_download=True,can_workflow=False),
        dict(id='builtin-readwrite',name='Read/Write',can_read=True,can_send=True,can_manage=False,can_bulk_send=False,can_download=True,can_workflow=True),
        dict(id='builtin-manager',name='PEC Manager',can_read=True,can_send=True,can_manage=True,can_bulk_send=False,can_download=True,can_workflow=True)])
    for table in ('mailbox_grants','group_mailbox_grants'):
        with op.batch_alter_table(table) as batch:
            batch.add_column(sa.Column('role_id',sa.String(36),nullable=True))
            batch.create_foreign_key('fk_'+table+'_role','mailbox_roles',['role_id'],['id'],ondelete='RESTRICT')
            batch.create_index('ix_'+table+'_role_id',['role_id'])
            batch.add_column(sa.Column('can_download',sa.Boolean(),nullable=True))
            batch.add_column(sa.Column('can_workflow',sa.Boolean(),nullable=True))
    op.add_column('users',sa.Column('profile',sa.JSON(),nullable=False,server_default=sa.text("'{}'")))
    op.add_column('users',sa.Column('admin_disabled',sa.Boolean(),nullable=False,server_default=sa.false()))
    # Preserve inactive directory identities until an admin explicitly re-enables them.
    op.execute(sa.text("UPDATE users SET admin_disabled = true WHERE active = false"))
    op.add_column('users',sa.Column('ldap_cache_hash',sa.Text(),nullable=True))
    op.add_column('users',sa.Column('ldap_cache_expires_at',sa.DateTime(timezone=True),nullable=True))
    for key in ('users_scope','groups_scope'):
        op.add_column('ldap_configuration',sa.Column(key,sa.String(12),nullable=False,server_default='subtree'))
    op.add_column('ldap_configuration',sa.Column('cache_hours',sa.Integer(),nullable=False,server_default='0'))
    op.add_column('ldap_configuration',sa.Column('profile_attribute_mapping',sa.JSON(),nullable=False,server_default=sa.text("'{}'")))
    op.add_column('mailboxes',sa.Column('consecutive_access_failures',sa.Integer(),nullable=False,server_default='0'))


def downgrade():
    # Lossy: only use backup/restore for operational rollback.
    op.drop_column('mailboxes','consecutive_access_failures')
    for k in ('cache_hours','profile_attribute_mapping','users_scope','groups_scope'):op.drop_column('ldap_configuration',k)
    for k in ('profile','admin_disabled','ldap_cache_hash','ldap_cache_expires_at'):op.drop_column('users',k)
    for table in ('mailbox_grants','group_mailbox_grants'):
        with op.batch_alter_table(table) as batch:
            batch.drop_constraint('fk_'+table+'_role',type_='foreignkey')
            batch.drop_index('ix_'+table+'_role_id')
            for key in ('role_id','can_download','can_workflow'):batch.drop_column(key)
    op.drop_table('mailbox_roles')
