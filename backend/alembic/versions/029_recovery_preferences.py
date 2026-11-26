"""Independent per-mailbox notifications and recovery guards."""
from alembic import op
import sqlalchemy as sa
revision='029_recovery_preferences'
down_revision='028_installation_mode'
branch_labels=None
depends_on=None


def upgrade():
    for name in ('in_app_enabled','sync_errors','quota_alerts'):
        op.add_column('mailbox_email_preferences',sa.Column(name,sa.Boolean(),nullable=False,server_default=sa.true()))
    for name in ('recovery_password_reset','mfa_reenroll_required'):
        op.add_column('users',sa.Column(name,sa.Boolean(),nullable=False,server_default=sa.false()))


def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
