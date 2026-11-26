"""Local password policy and session presence; preserve historical audit and preferences."""
from alembic import op
import sqlalchemy as sa
revision='030_password_presence'
down_revision='029_recovery_preferences'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('password_policy',sa.Column('id',sa.Integer,primary_key=True),sa.Column('min_length',sa.Integer,nullable=False,server_default='10'),*[sa.Column(k,sa.Integer,nullable=False,server_default='1') for k in ('uppercase','lowercase','digits','special')],sa.CheckConstraint('id = 1',name='ck_password_policy_singleton'))
    op.execute(sa.text('INSERT INTO password_policy (id) VALUES (1)'))
    op.create_table('signature_bindings',sa.Column('mailbox_id',sa.String(36),sa.ForeignKey('mailboxes.id',ondelete='CASCADE'),primary_key=True),sa.Column('scope',sa.String(8),primary_key=True),sa.Column('principal_id',sa.String(36),primary_key=True),sa.Column('signature_id',sa.String(36),sa.ForeignKey('mail_signatures.id',ondelete='CASCADE'),nullable=False),sa.CheckConstraint("scope IN ('all','user','group','default')",name='ck_signature_binding_scope'))
    op.create_index('ix_signature_bindings_signature_id','signature_bindings',['signature_id'])
    op.add_column('users',sa.Column('retired_email',sa.String(254)))
    op.add_column('users',sa.Column('personal_palette',sa.JSON()))
    op.add_column('theme_settings',sa.Column('force_theme',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.add_column('sessions',sa.Column('last_activity_at',sa.DateTime(timezone=True)))
    # Conservative merge: if either old channel was disabled, unified notifications stay disabled.
    op.execute(sa.text('UPDATE mailbox_email_preferences SET push_enabled = false, in_app_enabled = false WHERE NOT push_enabled OR NOT in_app_enabled'))

def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
