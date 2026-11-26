"""Personalised PEC campaigns and granular strong-auth policies (additive).

Revision ID: 010_campaigns_auth
Revises: 009_enterprise_ops
"""
from alembic import op
import sqlalchemy as sa
revision = '010_campaigns_auth'
down_revision = '009_enterprise_ops'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('strong_auth_policy', sa.String(12)))
    op.add_column('access_groups', sa.Column('strong_auth_policy', sa.String(12)))
    op.add_column('sessions', sa.Column('mfa_methods', sa.JSON(), nullable=False, server_default='[]'))
    op.add_column('login_challenges', sa.Column('completed_methods', sa.JSON(), nullable=False, server_default='[]'))
    op.create_table('strong_auth_settings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('global_policy', sa.String(12), nullable=False, server_default='optional'))
    op.create_table('bulk_settings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('min_interval_seconds', sa.Integer(), nullable=False, server_default='30'))
    op.create_table('bulk_campaigns',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('mailbox_id', sa.String(36), sa.ForeignKey('mailboxes.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_by_id', sa.String(36), sa.ForeignKey('users.id', ondelete='SET NULL')),
        sa.Column('name', sa.String(140), nullable=False),
        sa.Column('subject_template', sa.Text(), nullable=False),
        sa.Column('body_template', sa.Text(), nullable=False),
        sa.Column('status', sa.String(24), nullable=False, server_default='draft'),
        sa.Column('recipient_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('last_attempt_at', sa.DateTime(timezone=True)),
        sa.Column('completed_at', sa.DateTime(timezone=True)))
    op.create_index('ix_bulk_campaigns_mailbox_id', 'bulk_campaigns', ['mailbox_id'])
    op.create_index('ix_bulk_campaigns_status', 'bulk_campaigns', ['status'])
    op.create_index('ix_bulk_campaigns_mailbox_created', 'bulk_campaigns', ['mailbox_id','created_at'])
    op.create_table('bulk_recipients',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('campaign_id', sa.String(36), sa.ForeignKey('bulk_campaigns.id', ondelete='CASCADE'), nullable=False),
        sa.Column('ordinal', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(254), nullable=False),
        sa.Column('variables', sa.JSON(), nullable=False),
        sa.Column('subject', sa.Text(), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('status', sa.String(24), nullable=False, server_default='pending'),
        sa.Column('message_id', sa.String(36), sa.ForeignKey('messages.id', ondelete='SET NULL')),
        sa.Column('attempted_at', sa.DateTime(timezone=True)),
        sa.Column('finished_at', sa.DateTime(timezone=True)),
        sa.Column('error_type', sa.String(90)),
        sa.UniqueConstraint('campaign_id', 'ordinal'),
        sa.UniqueConstraint('campaign_id', 'email'))
    op.create_index('ix_bulk_recipients_campaign_id', 'bulk_recipients', ['campaign_id'])
    op.create_index('ix_bulk_recipients_queue', 'bulk_recipients', ['campaign_id', 'status', 'ordinal'])


def downgrade():
    raise RuntimeError('No destructive downgrade of PEC campaign or MFA records; restore a coherent backup')
