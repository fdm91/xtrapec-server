"""Configurable client IP trust; retain all historical data."""
from alembic import op
import sqlalchemy as sa
revision='021_client_ip'
down_revision='020_session_security'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('users',sa.Column('push_prompt_dismissed',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_table('client_ip_settings',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('source',sa.String(24),nullable=False),sa.Column('trusted_proxies',sa.JSON(),nullable=False))

    op.create_table('platform_extras',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('reputation_enabled',sa.Boolean(),nullable=False),sa.Column('reputation_allow',sa.JSON(),nullable=False),sa.Column('reputation_block',sa.JSON(),nullable=False),sa.Column('donation_url',sa.String(2048),nullable=False))

def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
