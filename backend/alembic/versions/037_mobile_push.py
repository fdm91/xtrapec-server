"""Additive native push queue; no changes to PEC contents or existing channels."""
from alembic import op
import sqlalchemy as sa

revision = '037_mobile_push'
down_revision = '036_rule_run_reports'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('mobile_push_devices',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('grant_hash', sa.String(64), nullable=False),
        sa.Column('grant_encrypted', sa.Text(), nullable=False),
        sa.Column('binding', sa.String(128), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('session_id'), sa.UniqueConstraint('grant_hash'))
    op.create_index('ix_mobile_push_devices_user_id','mobile_push_devices',['user_id'])
    op.create_index('ix_mobile_push_devices_expires_at','mobile_push_devices',['expires_at'])
    op.create_table('mobile_push_jobs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('device_id', sa.String(36), sa.ForeignKey('mobile_push_devices.id', ondelete='CASCADE'), nullable=False),
        sa.Column('notification_id', sa.String(36), sa.ForeignKey('notifications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('device_id','notification_id'))
    op.create_index('ix_mobile_push_jobs_queue','mobile_push_jobs',['status','created_at'])
    op.create_index('ix_mobile_push_jobs_created_at','mobile_push_jobs',['created_at'])


def downgrade():
    raise RuntimeError('Restore a coherent pre-upgrade backup; no automatic downgrade')
