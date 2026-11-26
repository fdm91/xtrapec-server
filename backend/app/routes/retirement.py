"""Administrative logical deletion with explicit work reassignment; historical identities remain."""
from datetime import datetime,timezone
import hashlib,json
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,Field
from sqlalchemy import select,or_,delete,update,func
from sqlalchemy.orm import Session as OrmSession
from app.dependencies import only_admin,mailbox_permissions
from app.database import get_db
from app.models import User,AccessGroup,Mailbox,Message,MessageAssignee,MessageGroupAssignee,PecReceipt,Session,LoginChallenge,ApiToken,MessageReplyLease,GroupMailboxGrant
from app.services.assignments import assigned_principals,replace_assignments
from app.services.reply_leases import active_lease
from app.services.auditing import audit
router=APIRouter(prefix='/retirement',tags=['Identity retirement'])
MAX_WORK=10000
class Choice(BaseModel):
    mailbox_id:str
    kind:Literal['ignore','user','group']
    target_id:str|None=None
class RetireIn(BaseModel):
    fingerprint:str=Field(min_length=64,max_length=64)
    choices:list[Choice]=Field(max_length=1000)
    confirmed:bool=False


def principal(db,kind,pid,actor,lock=False):
    model={'user':User,'group':AccessGroup}.get(kind)
    if not model:raise HTTPException(422,'Tipo assegnatario non valido')
    q=select(model).where(model.id==pid)
    row=db.scalar(q.with_for_update().execution_options(populate_existing=True) if lock else q)
    if not row or row.retired_at:raise HTTPException(404,'Assegnatario non trovato')
    if kind=='user' and (row.is_owner or row.id==actor.id):raise HTTPException(409,'Amministratore protetto')
    if kind=='user' and row.role=='admin' and not actor.is_owner:raise HTTPException(403,'Operazione amministrativa non autorizzata')
    return row


def work(db,kind,pid,lock=False):
    cond=or_(Message.assigned_to_user_id==pid,Message.id.in_(select(MessageAssignee.message_id).where(MessageAssignee.user_id==pid))) if kind=='user' else Message.id.in_(select(MessageGroupAssignee.message_id).where(MessageGroupAssignee.group_id==pid))
    q=select(Message).where(cond,Message.direction=='inbound',Message.workflow_state=='unmanaged',~Message.id.in_(select(PecReceipt.receipt_message_id))).order_by(Message.id).limit(MAX_WORK+1)
    rows=list(db.scalars(q.with_for_update().execution_options(populate_existing=True) if lock else q))
    if len(rows)>MAX_WORK:raise HTTPException(409,'Troppe PEC da riassegnare: operazione amministrativa assistita necessaria')
    return rows


def snapshot(db,rows):
    data=[(m.id,m.mailbox_id,assigned_principals(db,m)) for m in rows]
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()

@router.get('/{kind}/{pid}')
def preview(kind:str,pid:str,actor:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    principal(db,kind,pid,actor);rows=work(db,kind,pid)
    counts={}
    for msg in rows:counts[msg.mailbox_id]=counts.get(msg.mailbox_id,0)+1
    return {'fingerprint':snapshot(db,rows),'mailboxes':[{'id':bid,'name':db.get(Mailbox,bid).name,'count':n} for bid,n in counts.items()],'total':len(rows)}

@router.post('/{kind}/{pid}')
def retire(kind:str,pid:str,data:RetireIn,request:Request,actor:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    if not data.confirmed:raise HTTPException(422,'Conferma obbligatoria')
    if kind=='user':
        from app.routes.admin_actions import consume
        consume(db,request,actor,pid,'retire')
    principal(db,kind,pid,actor);rows=work(db,kind,pid,True)
    target=principal(db,kind,pid,actor,True)
    # Recheck after acquiring principal lock; assignment creators also lock target.
    current=work(db,kind,pid)
    if {m.id for m in rows}!={m.id for m in current} or snapshot(db,current)!=data.fingerprint:raise HTTPException(409,'Le assegnazioni sono cambiate: ricaricare il riepilogo')
    choices={c.mailbox_id:c for c in data.choices}
    if len(choices)!=len(data.choices) or set(choices)!={m.mailbox_id for m in rows}:raise HTTPException(422,'Indicare una scelta per ogni casella')
    if kind=='user' and target.role=='admin':
        others=db.scalar(select(func.count()).select_from(User).where(User.role=='admin',User.active.is_(True),User.id!=target.id))
        if not others:raise HTTPException(409,'Impossibile rimuovere l ultimo amministratore attivo')
    # No changes if an affected reply is being edited or an SMTP send is in flight.
    for msg in rows:
        if active_lease(db,db.get(MessageReplyLease,msg.id,populate_existing=True)):raise HTTPException(409,'PEC già assegnata o bloccata')
        box=db.get(Mailbox,msg.mailbox_id);choice=choices[box.id];before=assigned_principals(db,msg)
        users=[x for x in before['user_ids'] if not (kind=='user' and x==pid)];groups=[x for x in before['group_ids'] if not (kind=='group' and x==pid)]
        if choice.kind!='ignore':
            if not choice.target_id or choice.kind==kind and choice.target_id==pid:raise HTTPException(422,'Assegnatario sostitutivo non valido')
            replacement=principal(db,choice.kind,choice.target_id,actor,True)
            if choice.kind=='user':
                if not replacement.active or not mailbox_permissions(db,replacement,box)[0] or replacement.role=='admin':raise HTTPException(422,'Utente senza lettura autorizzata sulla casella')
                users.append(replacement.id)
            else:
                grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==replacement.id,GroupMailboxGrant.mailbox_id==box.id))
                if not replacement.active or not grant or not (grant.can_read or grant.can_manage):raise HTTPException(422,'Gruppo senza lettura autorizzata sulla casella')
                groups.append(replacement.id)
        # Disabled mailbox history is still eligible for explicit Ignore, never new grants.
        if not box.active:
            if choice.kind!='ignore':raise HTTPException(409,'Casella PEC disabilitata')
            if kind=='user':
                db.execute(delete(MessageAssignee).where(MessageAssignee.message_id==msg.id,MessageAssignee.user_id==pid))
                if msg.assigned_to_user_id==pid:msg.assigned_to_user_id=None
            else:db.execute(delete(MessageGroupAssignee).where(MessageGroupAssignee.message_id==msg.id,MessageGroupAssignee.group_id==pid))
        else:replace_assignments(db,box,msg,user_ids=users,group_ids=groups)
        audit(db,'message.assignments_changed',actor,request=request,mailbox_id=box.id,message_id=msg.id,details={'previous':before,'assigned':assigned_principals(db,msg),'reason':'principal_retired'})
    target.retired_at=datetime.now(timezone.utc);target.active=False
    if kind=='user':
        from app.services.ldap_cache import clear_cache
        target.admin_disabled=True;clear_cache(target)
        db.execute(delete(Session).where(Session.user_id==pid));db.execute(delete(LoginChallenge).where(LoginChallenge.user_id==pid));db.execute(update(ApiToken).where(ApiToken.created_by_id==pid,ApiToken.revoked_at.is_(None)).values(revoked_at=target.retired_at))
        from app.services.retired_users import scrub
        scrub(db,target)
    audit(db,'identity.retired',actor,request=request,details={'kind':kind,'target_id':pid,'unmanaged_count':len(rows),'choices':[c.model_dump() for c in data.choices]});db.commit()
    return {'ok':True,'count':len(rows)}
