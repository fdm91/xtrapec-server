"""Track read comments per user."""
from alembic import op
import sqlalchemy as sa

revision = '040_discussion_reads'
down_revision = '039_message_features'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'message_comment_reads',
        sa.Column('comment_id', sa.String(36), sa.ForeignKey('message_comments.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    )


def downgrade():
    op.drop_table('message_comment_reads')
