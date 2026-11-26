"""Add optional sanitized draft HTML and non-cascading forward source ID."""
from alembic import op
import sqlalchemy as sa
revision = '026_html_composer'
down_revision = '025_collaboration'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('drafts', sa.Column('body_html', sa.Text(), nullable=True))
    op.add_column('drafts', sa.Column('forward_message_id', sa.String(36), nullable=True))


def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
