"""Add encrypted comments, declared reply mode, transport classification and gateway binding."""
from alembic import op
import sqlalchemy as sa

revision = '039_message_features'
down_revision = '038_provider_retention'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('messages', sa.Column('transport_state', sa.String(24), nullable=False, server_default='unknown'))
    op.add_column('drafts', sa.Column('reply_mode', sa.String(12)))
    op.add_column('mobile_push_devices', sa.Column('gateway_id', sa.String(64)))
    # Old grants have no trusted origin binding. Require explicit registration again.
    op.execute(sa.text("UPDATE mobile_push_jobs SET status='suppressed' WHERE status='pending'"))
    op.create_table('message_comments',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('message_id', sa.String(36), sa.ForeignKey('messages.id', ondelete='CASCADE'), nullable=False),
        sa.Column('author_user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='SET NULL')),
        sa.Column('author_username', sa.String(120), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_message_comments_page', 'message_comments', ['message_id', 'created_at', 'id'])


def downgrade():
    raise RuntimeError('Restore the verified pre-upgrade backup to avoid losing discussions.')
