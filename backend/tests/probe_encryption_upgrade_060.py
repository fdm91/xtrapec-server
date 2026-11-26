from pathlib import Path
from tempfile import TemporaryDirectory
from sqlalchemy import create_engine,MetaData,Table,select,text
from sqlalchemy.orm import Session
from alembic import command
from alembic.config import Config
from app.config import get_settings
from app.models import Mailbox,Message
from app.services.storage import resolve_eml
from app.cli.encrypt_pec_archive import migrate
from datetime import datetime,timezone
import hashlib,uuid
with TemporaryDirectory() as work:
    root=Path(work)/'mail';root.mkdir();cfg=get_settings();cfg.database_url=f'sqlite+pysqlite:///{work}/test.sqlite';cfg.storage_root=str(root)
    ac=Config('alembic.ini');command.upgrade(ac,'030_password_presence')
    eng=create_engine(cfg.database_url);mid=str(uuid.uuid4());bid=str(uuid.uuid4());rel=bid+'/native/1.eml';raw=b'Subject: migration-sentinel-762\r\n\r\nsecret-body-485\r\n';(root/rel).parent.mkdir(parents=True);(root/rel).write_bytes(raw)
    with Session(eng) as s:
        s.add(Mailbox(id=bid,name='QA',email_address='box@example.org',initial_sync_policy='none',imap_host='imap.example.org',imap_username='box',imap_password_encrypted='synthetic',smtp_host='smtp.example.org',smtp_username='box',smtp_password_encrypted='synthetic'));s.commit()
    t=Table('messages',MetaData(),autoload_with=eng)
    with eng.begin() as c:
        vals=dict(id=mid,mailbox_id=bid,direction='inbound',sender='secret-sender@example.org',recipients=['box@example.org'],subject='migration-sentinel-762',body_text='secret-body-485',preview='secret-body-485',received_at=datetime.now(timezone.utc),workflow_state='unmanaged',raw_path=rel,eml_sha256=hashlib.sha256(raw).hexdigest(),size_bytes=len(raw),has_attachments=False,created_at=datetime.now(timezone.utc),cc=[],bcc=[],source_kind='native')
        # Only existing columns; older required fields with no defaults are checked by SQL.
        c.execute(t.insert().values(**{k:v for k,v in vals.items() if k in t.c}))
    command.upgrade(ac,'032_pec_encryption')
    with eng.begin() as c:
        before=tuple(c.execute(text('SELECT subject,body_text,sender,search_tokens FROM messages WHERE id=:id'),{'id':mid}).one())
    command.upgrade(ac,'head');command.upgrade(ac,'head')
    with eng.begin() as c:
        assert before==tuple(c.execute(text('SELECT subject,body_text,sender,search_tokens FROM messages WHERE id=:id'),{'id':mid}).one())
    with Session(eng) as s:
        msg=s.get(Message,mid);assert msg.subject=='migration-sentinel-762' and msg.body_text=='secret-body-485'
        row=s.execute(text('SELECT subject,body_text,sender,search_tokens FROM messages WHERE id=:id'),{'id':mid}).one();assert row[0].startswith('xp1:') and 'migration-sentinel' not in str(row) and 'secret-sender' not in str(row)
        assert migrate(s,root)['plaintext']==1
        assert migrate(s,root,True)['verified']==1
        assert migrate(s,root,True)['encrypted']==1
        assert resolve_eml(rel).read_bytes()==raw and raw not in (root/rel).read_bytes()
        assert not s.execute(text('PRAGMA foreign_key_check')).all()
    print('PASS: populated legacy SQLite 030 -> current head, repeat, SQL ciphertext, EML conversion/repeat, FK check')
