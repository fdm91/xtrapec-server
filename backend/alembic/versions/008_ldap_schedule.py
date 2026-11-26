"""Optional LDAP sync scheduling, disabled by default.
Revision ID: 008_ldap_schedule
Revises: 007_shared_labels
"""
from alembic import op
import sqlalchemy as sa
revision='008_ldap_schedule'
down_revision='007_shared_labels'
branch_labels=None
depends_on=None
def upgrade():
    op.add_column('ldap_configuration',sa.Column('sync_interval_minutes',sa.Integer(),nullable=False,server_default='0'))
    op.add_column('ldap_configuration',sa.Column('last_sync_at',sa.DateTime(timezone=True)))
    op.add_column('ldap_configuration',sa.Column('last_sync_error',sa.String(100)))
def downgrade():
    raise RuntimeError('Restore from a validated database backup')
