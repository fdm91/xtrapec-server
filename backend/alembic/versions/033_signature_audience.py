"""Optional, mailbox-scoped signature distribution; no encrypted data rewrite."""
from alembic import op
import sqlalchemy as sa
revision='033_signature_audience'
down_revision='032_pec_encryption'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('mail_signatures',sa.Column('restricted',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_table('signature_audiences',sa.Column('signature_id',sa.String(36),sa.ForeignKey('mail_signatures.id',ondelete='CASCADE'),primary_key=True),sa.Column('scope',sa.String(8),primary_key=True),sa.Column('principal_id',sa.String(36),primary_key=True),sa.CheckConstraint("scope IN ('user','group')",name='ck_signature_audience_scope'))

def downgrade():
    raise RuntimeError('Restore a coherent pre-upgrade backup; no automatic downgrade')
