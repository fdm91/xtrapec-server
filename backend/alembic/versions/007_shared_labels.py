"""Shared label applicability without changing legacy label ownership.
Revision ID: 007_shared_labels
Revises: 006_ldap_group_acl
"""
from alembic import op
import sqlalchemy as sa
revision='007_shared_labels'
down_revision='006_ldap_group_acl'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('label_mailboxes',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('label_id',sa.String(36),sa.ForeignKey('labels.id',ondelete='CASCADE'),nullable=False),
        sa.Column('mailbox_id',sa.String(36),sa.ForeignKey('mailboxes.id',ondelete='CASCADE'),nullable=False),
        sa.UniqueConstraint('label_id','mailbox_id'))
    op.create_index('ix_label_mailboxes_label_id','label_mailboxes',['label_id'])
    op.create_index('ix_label_mailboxes_mailbox_id','label_mailboxes',['mailbox_id'])

def downgrade():
    raise RuntimeError('Usare il backup coerente DB+EML per ripristinare la versione precedente')
