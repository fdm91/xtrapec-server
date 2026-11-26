"""Installation mode and one-to-one private ownership. Existing databases stay enterprise."""
from alembic import op
import sqlalchemy as sa
revision = '028_installation_mode'
down_revision = '027_impersonation'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('installation_mode', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('mode', sa.String(12), nullable=False),
        sa.CheckConstraint('id = 1', name='ck_installation_singleton'),
        sa.CheckConstraint("mode IN ('pending', 'enterprise', 'private')", name='ck_installation_mode'))
    # Existing accounts, mailboxes or historical data are never converted to private.
    conn = op.get_bind()
    existing = any(conn.scalar(sa.text('SELECT COUNT(*) FROM ' + table)) for table in ('users','mailboxes','messages'))
    conn.execute(sa.text('INSERT INTO installation_mode (id, mode) VALUES (1, :mode)'), {'mode':'enterprise' if existing else 'pending'})
    if conn.dialect.name=='postgresql':
        op.execute("""CREATE FUNCTION xtrapec_lock_installation_mode() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
          IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'Installation mode is permanent'; END IF;
          IF NEW.id <> OLD.id OR (OLD.mode <> 'pending' AND NEW.mode <> OLD.mode) THEN RAISE EXCEPTION 'Installation mode is permanent'; END IF;
          RETURN NEW; END; $$""")
        op.execute("CREATE TRIGGER lock_installation_mode BEFORE UPDATE OR DELETE ON installation_mode FOR EACH ROW EXECUTE FUNCTION xtrapec_lock_installation_mode()")
    elif conn.dialect.name=='sqlite':
        op.execute("CREATE TRIGGER lock_installation_mode_update BEFORE UPDATE ON installation_mode WHEN NEW.id <> OLD.id OR (OLD.mode <> 'pending' AND NEW.mode <> OLD.mode) BEGIN SELECT RAISE(ABORT,'Installation mode is permanent'); END")
        op.execute("CREATE TRIGGER lock_installation_mode_delete BEFORE DELETE ON installation_mode BEGIN SELECT RAISE(ABORT,'Installation mode is permanent'); END")
    with op.batch_alter_table('mailbox_grants') as batch:
        batch.add_column(sa.Column('private_binding',sa.Boolean(),nullable=False,server_default=sa.false()))
        batch.create_check_constraint('ck_private_binding_rights', 'NOT private_binding OR (can_read AND can_send AND NOT can_manage AND NOT can_bulk_send AND NOT can_reply_only AND NOT can_claim_unassigned AND role_id IS NULL AND can_download IS TRUE AND can_workflow IS TRUE)')
    for name,column in [('uq_private_user','user_id'),('uq_private_mailbox','mailbox_id')]:
        op.create_index(name,'mailbox_grants',[column],unique=True,postgresql_where=sa.text('private_binding'),sqlite_where=sa.text('private_binding = 1'))
    op.add_column('user_email_preferences',sa.Column('push_enabled',sa.Boolean(),nullable=False,server_default=sa.true()))
    for name in ('dashboard_visible','push_enabled'):
        op.add_column('mailbox_email_preferences',sa.Column(name,sa.Boolean(),nullable=False,server_default=sa.true()))


def downgrade():
    raise RuntimeError('Restore coherent backup; no automatic downgrade')
