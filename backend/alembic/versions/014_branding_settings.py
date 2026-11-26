"""Optional administrator-managed sidebar logo; attribution remains static."""
from alembic import op
import sqlalchemy as sa

revision = '014_branding_settings'
down_revision = '013_imap_sources_archive'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('branding_settings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('logo_png', sa.LargeBinary(), nullable=False),
        sa.Column('revision', sa.String(64), nullable=False),
        sa.CheckConstraint('id = 1', name='ck_branding_singleton'))

def downgrade():
    op.drop_table('branding_settings')
