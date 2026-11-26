"""Introduce strong login factors and atomic challenge records.

Revision ID: 005_auth_factors
Revises: 004_admin_mailbox_rules
"""
from alembic import op
import sqlalchemy as sa
revision = '005_auth_factors'
down_revision = '004_admin_mailbox_rules'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('users', sa.Column('totp_secret_encrypted', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('totp_last_counter', sa.BigInteger(), nullable=True))
    op.add_column('users', sa.Column('mfa_required', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('sessions', sa.Column('mfa_pending', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('sessions', sa.Column('mfa_verified', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_table('login_challenges',
      sa.Column('id', sa.String(36), primary_key=True),
      sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
      sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
      sa.Column('purpose', sa.String(25), nullable=False),
      sa.Column('challenge', sa.Text()), sa.Column('secret_encrypted', sa.Text()),
      sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
      sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
      sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index('ix_login_challenges_token_hash','login_challenges',['token_hash'])
    op.create_index('ix_login_challenges_user_id','login_challenges',['user_id'])
    op.create_table('passkeys',
      sa.Column('id', sa.String(36), primary_key=True),
      sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
      sa.Column('label', sa.String(100), server_default='Passkey', nullable=False),
      sa.Column('credential_id', sa.Text(), nullable=False, unique=True),
      sa.Column('credential_public_key', sa.Text(), nullable=False),
      sa.Column('sign_count', sa.BigInteger(), server_default='0', nullable=False),
      sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
      sa.Column('last_used_at', sa.DateTime(timezone=True)))
    op.create_index('ix_passkeys_user_id','passkeys',['user_id'])

def downgrade():
    op.drop_index('ix_passkeys_user_id', table_name='passkeys')
    op.drop_table('passkeys')
    op.drop_index('ix_login_challenges_user_id', table_name='login_challenges')
    op.drop_index('ix_login_challenges_token_hash', table_name='login_challenges')
    op.drop_table('login_challenges')
    op.drop_column('sessions', 'mfa_verified')
    op.drop_column('sessions', 'mfa_pending')
    op.drop_column('users', 'mfa_required')
    op.drop_column('users', 'totp_last_counter')
    op.drop_column('users', 'totp_secret_encrypted')
