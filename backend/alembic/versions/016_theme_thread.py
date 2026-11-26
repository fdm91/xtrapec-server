"""Add isolated global theme settings and nullable RFC thread metadata."""
from alembic import op
import sqlalchemy as sa
revision = '016_theme_thread'
down_revision = '015_identity_roles_health'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('operator_acknowledgements',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('message_id', sa.String(36), sa.ForeignKey('messages.id', ondelete='CASCADE'), nullable=False),
        sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('user_id','message_id'))
    op.create_index('ix_operator_acknowledgements_user_id','operator_acknowledgements',['user_id'])
    op.create_index('ix_operator_acknowledgements_message_id','operator_acknowledgements',['message_id'])
    op.create_table('theme_settings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('preset', sa.String(24), nullable=False),
        sa.Column('login_theme', sa.String(10), nullable=False),
        sa.Column('primary', sa.String(7), nullable=False),
        sa.Column('accent', sa.String(7), nullable=False),
        sa.CheckConstraint('id = 1', name='ck_theme_singleton'))
    op.add_column('messages', sa.Column('rfc_thread_id', sa.String(998), nullable=True))
    op.add_column('messages', sa.Column('rfc_message_id', sa.String(998), nullable=True))
    op.create_index('ix_messages_mailbox_rfc_thread', 'messages', ['mailbox_id','rfc_thread_id'])
    op.create_index('ix_messages_mailbox_rfc_id', 'messages', ['mailbox_id','rfc_message_id'])


def downgrade():
    op.drop_index('ix_messages_mailbox_rfc_id', table_name='messages')
    op.drop_index('ix_messages_mailbox_rfc_thread', table_name='messages')
    op.drop_column('messages','rfc_message_id')
    op.drop_column('messages','rfc_thread_id')
    op.drop_table('theme_settings')
    op.drop_table('operator_acknowledgements')
