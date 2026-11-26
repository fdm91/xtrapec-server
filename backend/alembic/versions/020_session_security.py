"""Session policy, private session metadata, remember choice on login challenge."""
from alembic import op
import sqlalchemy as sa
revision = '020_session_security'
down_revision = '019_ldap_monitoring'
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == 'postgresql':
        op.execute("SET LOCAL lock_timeout = '5s'")
    op.create_table('session_settings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('remember_enabled', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('remember_default', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.CheckConstraint('duration_minutes BETWEEN 1 AND 43200', name='ck_session_duration'),
        sa.CheckConstraint('NOT remember_default OR remember_enabled', name='ck_session_remember_default'))
    op.add_column('sessions', sa.Column('remembered', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('sessions', sa.Column('login_ip', sa.String(64), nullable=True))
    op.add_column('sessions', sa.Column('user_agent', sa.String(512), nullable=True))
    op.add_column('login_challenges', sa.Column('remember_requested', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index('ix_sessions_user_expiry', 'sessions', ['user_id', 'expires_at'])


def downgrade():
    raise RuntimeError('Restore coherent database and EML backup; no automatic downgrade.')
