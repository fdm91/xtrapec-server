"""Add opt-in backup catalogue and plans; permit admin-only platform notifications."""
from alembic import op
import sqlalchemy as sa
revision='023_backups'
down_revision='022_log_policy'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('backup_remotes',sa.Column('alias',sa.String(64),primary_key=True),sa.Column('kind',sa.String(20),nullable=False),sa.Column('encrypted_options',sa.Text(),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('backup_plans',sa.Column('id',sa.String(36),primary_key=True),sa.Column('name',sa.String(120),nullable=False),sa.Column('settings',sa.JSON(),nullable=False),sa.Column('last_scheduled_date',sa.String(10)),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('backup_jobs',sa.Column('id',sa.String(36),primary_key=True),sa.Column('plan_id',sa.String(36),sa.ForeignKey('backup_plans.id',ondelete='SET NULL')),sa.Column('settings',sa.JSON(),nullable=False),sa.Column('operation',sa.String(12),nullable=False),sa.Column('source_id',sa.String(36)),sa.Column('automatic',sa.Boolean(),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.Column('started_at',sa.DateTime(timezone=True)),sa.Column('finished_at',sa.DateTime(timezone=True)),sa.Column('size_bytes',sa.BigInteger()),sa.Column('sha256',sa.String(64)),sa.Column('manifest',sa.JSON()),sa.Column('error',sa.String(100)),sa.Column('retention_error',sa.String(100)))
    op.create_index('ix_backup_jobs_plan_id','backup_jobs',['plan_id']);op.create_index('ix_backup_jobs_status','backup_jobs',['status'])
    with op.batch_alter_table('notifications') as batch:
        batch.alter_column('mailbox_id',existing_type=sa.String(36),nullable=True)

def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
