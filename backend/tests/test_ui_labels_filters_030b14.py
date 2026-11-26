"""Beta.14 regression: IMAP label repair and server-side filters before pagination."""
import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import (User, Mailbox, MailboxFolder, Label, Message, MessageLabel,
                        MessageImapLocation, Draft, DraftAttachment, BulkCampaign)
from app.services.imap_discovery import folder_short_name, folder_label, LABEL_PALETTE
from app.services.folder_mapping import configure_folders, reconcile_folder_labels
from app.routes.messages import list_messages
from app.routes.workflow import update_label_color
from app.routes.drafts import list_drafts
from app.routes.bulk_campaigns import list_campaigns
from app.schemas import LabelColorIn


@pytest.fixture
def env():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine, expire_on_commit=False)()
    admin=User(username='owner14',email='owner14@example.org',role='admin',is_owner=True,password_hash='x')
    reader=User(username='reader14',email='reader14@example.org',role='operator',password_hash='x')
    box=Mailbox(name='Test PEC',email_address='test@pec.it',imap_host='imap.invalid',
        imap_username='test@pec.it',imap_password_encrypted='x',imap_folder='INBOX',
        smtp_host='smtp.invalid',smtp_username='test@pec.it',smtp_password_encrypted='x',
        initial_sync_policy='none')
    db.add_all([admin,reader,box]);db.commit()
    try:yield db,admin,reader,box
    finally:db.close();engine.dispose()


def request():
    return Request({'type':'http','method':'PATCH','path':'/api/v1/workflow',
                    'headers':[],'client':('127.0.0.1',10000),'scheme':'https','server':('test',443)})


def test_nested_folders_use_only_leaf_name():
    assert folder_short_name('INBOX.Contratti') == 'Contratti'
    assert folder_short_name('INBOX/Contratti') == 'Contratti'
    assert folder_short_name('INBOX.Clienti.Contratti') == 'Contratti'
    assert folder_short_name('Clienti/2026/Fatture') == 'Fatture'
    assert folder_short_name('Contratti') == 'Contratti'


def test_auto_label_colors_are_distinct_and_avoid_brand_palette(env):
    db,admin,reader,box=env
    ids=[folder_label(db,box.id,f'INBOX/{i}') for i in range(5)]
    colors=[db.get(Label,i).color for i in ids]
    assert len(set(colors)) == 5
    assert all(c in LABEL_PALETTE for c in colors)
    assert '#247a98' not in colors
    assert all(db.get(Label,i).created_by_id is None for i in ids)


def test_repair_existing_imported_label_preserves_links_and_uid(env):
    db,admin,reader,box=env
    old=Label(mailbox_id=box.id,name='INBOX.Contratti',color='#247a98')
    db.add(old);db.flush()
    folder=MailboxFolder(mailbox_id=box.id,remote_name='INBOX.Contratti',kind='inbound',
                         label_id=old.id,next_uid=317,uidvalidity='2026')
    msg=Message(mailbox_id=box.id,direction='inbound',subject='Contratto da firmare')
    db.add_all([folder,msg]);db.flush()
    db.add(MessageImapLocation(folder_id=folder.id,message_id=msg.id,uidvalidity='2026',imap_uid=316))
    db.commit()
    result=reconcile_folder_labels(db,folder)
    db.commit()
    assert result == {'renamed':True,'linked':1,'collision':False}
    assert old.name=='Contratti' and old.color in LABEL_PALETTE
    assert folder.next_uid == 317 and folder.uidvalidity=='2026'
    assert db.scalar(select(MessageLabel).where(MessageLabel.message_id==msg.id,
                                               MessageLabel.label_id==old.id)) is not None
    assert reconcile_folder_labels(db,folder)['linked']==0


def test_repair_does_not_rename_manual_label_or_reset_cursor(env):
    db,admin,reader,box=env
    label=Label(mailbox_id=box.id,name='INBOX.Contratti',color='#202020',created_by_id=admin.id)
    db.add(label);db.flush()
    folder=MailboxFolder(mailbox_id=box.id,remote_name='INBOX.Contratti',kind='inbound',
                         label_id=label.id,next_uid=40)
    db.add(folder);db.commit()
    assert reconcile_folder_labels(db,folder)['renamed'] is False
    assert label.name=='INBOX.Contratti' and label.color=='#202020' and folder.next_uid==40


def test_edit_label_color_needs_manager_and_preserves_associations(env):
    db,admin,reader,box=env
    label=Label(mailbox_id=box.id,name='Contratti',color='#B45309')
    msg=Message(mailbox_id=box.id,direction='inbound',subject='hello')
    db.add_all([label,msg]);db.flush()
    db.add(MessageLabel(message_id=msg.id,label_id=label.id));db.commit()
    changed=update_label_color(box.id,label.id,LabelColorIn(color='#ee0066'),request(),admin,db)
    assert changed['color']=='#EE0066'
    assert db.scalar(select(MessageLabel).where(MessageLabel.message_id==msg.id,MessageLabel.label_id==label.id))
    with pytest.raises(HTTPException) as exc:
        update_label_color(box.id,label.id,LabelColorIn(color='#FFFFFF'),request(),reader,db)
    assert exc.value.status_code == 403


def test_server_message_filters_before_pagination_and_are_scoped(env):
    db,admin,reader,box=env
    label=Label(mailbox_id=box.id,name='Contratti',color='#B45309')
    db.add(label);db.flush()
    messages=[]
    for i in range(5):
        m=Message(mailbox_id=box.id,direction='inbound',subject=f'Contratti {i}',
                  sender='avvocato@pec.it' if i%2==0 else 'azienda@pec.it',
                  recipients=['destinatario@pec.it'])
        db.add(m);db.flush();messages.append(m)
        if i>=3:db.add(MessageLabel(message_id=m.id,label_id=label.id))
    db.commit()
    filtered=list_messages(direction='inbound',label_id=label.id,offset=1,limit=1,user=admin,db=db)
    assert filtered['total']==2 and len(filtered['items'])==1
    assert filtered['items'][0]['labels'][0]['name']=='Contratti'
    absent=list_messages(direction='inbound',label_state='without',limit=20,user=admin,db=db)
    assert absent['total']==3
    specific=list_messages(direction='inbound',sender='avvocato@pec.it',limit=20,user=admin,db=db)
    assert specific['total']==3
    recipients=list_messages(direction='inbound',recipient='destinatario',limit=20,user=admin,db=db)
    assert recipients['total']==5
    with pytest.raises(HTTPException):
        list_messages(direction='inbound',label_state='invalid',user=admin,db=db)
    from app.models import MailboxGrant
    db.add(MailboxGrant(user_id=reader.id,mailbox_id=box.id,can_read=True));db.commit()
    limited=list_messages(direction='inbound',label_id=label.id,limit=5,user=reader,db=db)
    assert limited['total']==2


def test_draft_and_campaign_filters_are_pre_paginated(env):
    db,admin,reader,box=env
    drafts=[]
    for i in range(4):
        d=Draft(mailbox_id=box.id,owner_id=admin.id,subject=f'Bozza contratto {i}',
                recipients=['cliente@pec.it'],status='draft')
        db.add(d);db.flush();drafts.append(d)
    db.add(DraftAttachment(draft_id=drafts[2].id,filename='contratto.pdf',
                           content_type='application/pdf',size_bytes=30,stored_path='x'))
    campaigns=[]
    for name,status in [('Invio contratti','draft'),('Invio bollette','paused'),('Invio urgente','draft')]:
        c=BulkCampaign(mailbox_id=box.id,created_by_id=admin.id,name=name,status=status,
                       recipient_count=0,subject_template='Test',body_template='Test')
        db.add(c);campaigns.append(c)
    db.commit()
    filtered=list_drafts(paginated=True,q='contratto',attachments='with',offset=0,limit=10,user=admin,db=db)
    assert filtered['total']==1 and filtered['items'][0]['subject']=='Bozza contratto 2'
    filtered=list_drafts(paginated=True,mailbox_id=box.id,attachments='without',offset=1,limit=1,user=admin,db=db)
    assert filtered['total']==3 and len(filtered['items'])==1
    visible=list_campaigns(mailbox_id=box.id,q='Invio',status='draft',limit=1,offset=1,user=admin,db=db)
    assert visible['total']==2 and len(visible['items'])==1
