"""Per-mailbox notification matrix and verified reply marker."""
from alembic import op
import sqlalchemy as sa
revision='031_notification_matrix'
down_revision='030_password_presence'
branch_labels=None
depends_on=None
KEYS=('new_mail','assigned','sync_errors','quota_alerts')
def upgrade():
    for k in KEYS:
        op.add_column('mailbox_email_preferences',sa.Column('notify_'+k,sa.Boolean(),nullable=False,server_default=sa.true()))
        op.execute(sa.text('UPDATE mailbox_email_preferences SET notify_'+k+' = false WHERE NOT push_enabled OR NOT in_app_enabled'))
    op.add_column('messages',sa.Column('replied_at',sa.DateTime(timezone=True)))

def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
