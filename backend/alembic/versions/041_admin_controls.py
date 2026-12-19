"""Administrative scoring and Android discovery overrides."""
from alembic import op
import sqlalchemy as sa

revision = '041_admin_controls'
down_revision = '040_discussion_reads'


def upgrade():
    for name in ('spam_policy', 'android_gateway'):
        op.add_column('platform_extras', sa.Column(name, sa.JSON(), nullable=True))


def downgrade():
    for name in ('android_gateway', 'spam_policy'):
        op.drop_column('platform_extras', name)
