"""Runtime-only administrative visibility preview. Existing sessions stay normal."""
from alembic import op
import sqlalchemy as sa
revision = '027_impersonation'
down_revision = '026_html_composer'
branch_labels = None
depends_on = None


def upgrade():
    for name, typ in [('preview_target_id', sa.String(36)), ('preview_context', sa.String(36)), ('preview_expires_at', sa.DateTime(timezone=True)), ('preview_method', sa.String(12))]:
        op.add_column('sessions', sa.Column(name, typ, nullable=True))
    op.add_column('login_challenges', sa.Column('bound_session_id', sa.String(36), nullable=True))
    op.add_column('login_challenges', sa.Column('target_user_id', sa.String(36), nullable=True))
    op.create_index('ix_login_challenge_bound_session', 'login_challenges', ['bound_session_id'], unique=True)


def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
