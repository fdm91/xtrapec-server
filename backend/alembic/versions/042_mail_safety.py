"""Local antivirus verdict cache."""
from alembic import op
import sqlalchemy as sa

revision = '042_mail_safety'
down_revision = '041_admin_controls'


def upgrade():
    op.create_table(
        'mail_scan_results',
        sa.Column('digest', sa.String(64), primary_key=True),
        sa.Column('state', sa.String(16), nullable=False),
        sa.Column('engine', sa.String(120), nullable=False),
        sa.Column('checked_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table('mail_scan_results')
