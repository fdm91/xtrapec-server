"""Mailbox description and nested boolean rules.

Revision ID: 004_admin_mailbox_rules
Revises: 003_inapp_notifications
"""
from alembic import op
import sqlalchemy as sa
revision = '004_admin_mailbox_rules'
down_revision = '003_inapp_notifications'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('mailboxes', sa.Column('description', sa.Text(), nullable=False, server_default=''))
    op.add_column('assignment_rules', sa.Column('expression', sa.JSON(), nullable=True))

def downgrade():
    op.drop_column('assignment_rules', 'expression')
    op.drop_column('mailboxes', 'description')
