"""Add optional LDAP failover and actual primary IMAP check timestamps."""
from alembic import op
import sqlalchemy as sa
revision='019_ldap_monitoring'
down_revision='018_reliability'
branch_labels=None
depends_on=None

def upgrade():
    if op.get_bind().dialect.name=='postgresql':
        op.execute("SET LOCAL lock_timeout = '5s'")
    op.add_column('ldap_configuration',sa.Column('secondary_host',sa.String(253),nullable=True))
    op.add_column('mailboxes',sa.Column('last_access_check_at',sa.DateTime(timezone=True),nullable=True))

def downgrade():
    raise RuntimeError('Restore coherent database and EML backup; no automatic downgrade.')
