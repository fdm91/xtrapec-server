"""Independent bulk-send rights (default deny) for existing grants.

Revision ID: 011_bulk_access_ui
Revises: 010_campaigns_auth
"""
from alembic import op
import sqlalchemy as sa
revision = '011_bulk_access_ui'
down_revision = '010_campaigns_auth'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('mailbox_grants', sa.Column('can_bulk_send', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('group_mailbox_grants', sa.Column('can_bulk_send', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    raise RuntimeError('Non-destruttivo: per tornare alla versione precedente ripristinare il backup coerente')
