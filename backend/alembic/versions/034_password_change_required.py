"""Require a personal password after administrator-issued local credentials."""
from alembic import op
import sqlalchemy as sa
revision='034_password_change_required'
down_revision='033_signature_audience'
branch_labels=None
depends_on=None


def upgrade():
    op.add_column('users', sa.Column('password_change_required', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    raise RuntimeError('Restore a coherent pre-upgrade backup; no automatic downgrade')
