"""Encrypt PEC payloads at application level and replace plaintext search indexes.

Run offline with all writers stopped. Historical physical pages/WAL/backups need
separate clean-cluster cutover and retention handling. No downgrade.
"""
from alembic import op
import sqlalchemy as sa
from app.services.pec_crypto import FIELDS, INDEX_FIELDS, TOKEN_TYPE, derived, seal_value, open_value, key
revision='032_pec_encryption'
down_revision='031_notification_matrix'
branch_labels=None
depends_on=None


def upgrade():
    conn=op.get_bind();pg=conn.dialect.name=='postgresql'
    key('aead')  # Fail before any change if the installation key is missing.
    if pg:op.drop_index('ix_messages_word_search',table_name='messages')
    for table,name in [('messages','ix_messages_mailbox_rfc_thread'),('messages','ix_messages_mailbox_rfc_id'),('pec_receipts','ix_receipts_original_ref')]:
        op.drop_index(name,table_name=table)
    for table,fields in INDEX_FIELDS.items():
        for field in fields:op.add_column(table,sa.Column(field,TOKEN_TYPE if field.endswith('_tokens') else sa.String(64),nullable=True))
    for name,kinds in FIELDS.items():
        if name == 'message_comments':  # Introduced encrypted in revision 039.
            continue
        table=sa.Table(name,sa.MetaData(),autoload_with=conn)
        if pg:
            for field in kinds.get('text',()):
                col=table.c[field]
                if not isinstance(col.type,sa.Text):op.alter_column(name,field,existing_type=col.type,type_=sa.Text(),existing_nullable=col.nullable)
        last=None
        while True:
            fields=[f for group in kinds.values() for f in group]
            q=sa.select(table.c.id,*[table.c[f] for f in fields]).order_by(table.c.id).limit(100)
            if last is not None:q=q.where(table.c.id>last)
            rows=conn.execute(q).mappings().all()
            if not rows:break
            for row in rows:
                values=derived(name,row)
                for kind,group in kinds.items():
                    for field in group:
                        value=row[field];ctx=name+'.'+field
                        encrypted=seal_value(value,ctx,kind)
                        if open_value(encrypted,ctx,kind)!=value:raise RuntimeError('Encryption roundtrip failed')
                        values[field]=encrypted
                conn.execute(table.update().where(table.c.id==row['id']).values(**values))
            last=rows[-1]['id']
    for name,fields in [('ix_messages_mailbox_thread_blind',['mailbox_id','thread_blind']),('ix_messages_mailbox_rfc_blind',['mailbox_id','rfc_blind']),('ix_messages_mailbox_internet_blind',['mailbox_id','internet_blind']),('ix_messages_mailbox_subject_blind',['mailbox_id','subject_blind'])]:op.create_index(name,'messages',fields)
    for name,col in [('ix_messages_word_blind','search_tokens'),('ix_messages_contact_blind','contact_tokens')]:
        op.create_index(name,'messages',[col],**({'postgresql_using':'gin'} if pg else {}))
    op.create_index('ix_receipts_reference_blind','pec_receipts',['reference_blind'])
    op.create_index('ix_bulk_recipient_email_blind','bulk_recipients',['campaign_id','email_blind'],unique=True)
    op.create_index('ix_bulk_attachments_email_blind','bulk_attachments',['email_blind'])
    if pg:
        for col in ('search_tokens','contact_tokens'):op.alter_column('messages',col,nullable=False)


def downgrade():
    raise RuntimeError('Restore the verified pre-upgrade backup; no plaintext downgrade.')
