"""Groups, LDAP directory and protected bootstrap owner.
Revision ID: 006_ldap_group_acl
Revises: 005_auth_factors
"""
from alembic import op
import sqlalchemy as sa
revision = '006_ldap_group_acl'
down_revision = '005_auth_factors'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('users', sa.Column('is_owner', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('users', sa.Column('account_source', sa.String(12), nullable=False, server_default='local'))
    op.add_column('users', sa.Column('ldap_dn', sa.Text()))
    conn=op.get_bind()
    owner_id=conn.execute(sa.text("SELECT id FROM users WHERE role='admin' ORDER BY created_at, id LIMIT 1")).scalar()
    if owner_id:
        conn.execute(sa.text('UPDATE users SET is_owner = :yes WHERE id = :id'),{'yes':True,'id':owner_id})
    op.create_table('access_groups',sa.Column('id',sa.String(36),primary_key=True),sa.Column('name',sa.String(160),nullable=False),sa.Column('source',sa.String(12),nullable=False,server_default='local'),sa.Column('external_id',sa.String(255),unique=True),sa.Column('ldap_dn',sa.Text()),sa.Column('active',sa.Boolean(),nullable=False,server_default=sa.true()))
    op.create_table('group_members',sa.Column('id',sa.String(36),primary_key=True),sa.Column('group_id',sa.String(36),sa.ForeignKey('access_groups.id',ondelete='CASCADE'),nullable=False),sa.Column('user_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.UniqueConstraint('group_id','user_id'))
    op.create_index('ix_group_members_group_id','group_members',['group_id'])
    op.create_index('ix_group_members_user_id','group_members',['user_id'])
    op.create_table('group_mailbox_grants',sa.Column('id',sa.String(36),primary_key=True),sa.Column('group_id',sa.String(36),sa.ForeignKey('access_groups.id',ondelete='CASCADE'),nullable=False),sa.Column('mailbox_id',sa.String(36),sa.ForeignKey('mailboxes.id',ondelete='CASCADE'),nullable=False),sa.Column('can_read',sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column('can_send',sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column('can_manage',sa.Boolean(),nullable=False,server_default=sa.false()),sa.UniqueConstraint('group_id','mailbox_id'))
    op.create_index('ix_group_mailbox_grants_group_id','group_mailbox_grants',['group_id'])
    op.create_index('ix_group_mailbox_grants_mailbox_id','group_mailbox_grants',['mailbox_id'])
    op.create_table('ldap_configuration',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('enabled',sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column('host',sa.String(253),nullable=False,server_default=''),sa.Column('port',sa.Integer(),nullable=False,server_default='636'),sa.Column('transport',sa.String(12),nullable=False,server_default='ldaps'),sa.Column('bind_dn',sa.Text(),nullable=False,server_default=''),sa.Column('bind_password_encrypted',sa.Text()),sa.Column('users_base_dn',sa.Text(),nullable=False,server_default=''),sa.Column('groups_base_dn',sa.Text(),nullable=False,server_default=''),sa.Column('user_filter',sa.Text(),nullable=False,server_default='(objectClass=user)'),sa.Column('group_filter',sa.Text(),nullable=False,server_default='(objectClass=group)'),sa.Column('username_attribute',sa.String(64),nullable=False,server_default='sAMAccountName'),sa.Column('first_name_attribute',sa.String(64),nullable=False,server_default='givenName'),sa.Column('last_name_attribute',sa.String(64),nullable=False,server_default='sn'),sa.Column('email_attribute',sa.String(64),nullable=False,server_default='mail'),sa.Column('group_name_attribute',sa.String(64),nullable=False,server_default='cn'),sa.Column('group_member_attribute',sa.String(64),nullable=False,server_default='member'))

def downgrade():
    raise RuntimeError('Downgrade non distruttivo non disponibile: ripristinare DB+EML da backup coerente')
