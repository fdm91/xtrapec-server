from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.dependencies import only_admin
from app.database import get_db
from app.models import User,AccessGroup,Mailbox
from app.services.auditing import audit
router=APIRouter(prefix='/composition',tags=['Composition policies'])
class BccPolicy(BaseModel):
    allow_bcc:bool

def target(db,kind,target_id):
    model={'user':User,'group':AccessGroup,'mailbox':Mailbox}.get(kind)
    if model is None:raise HTTPException(422,'Tipo assegnatario non valido')
    row=db.get(model,target_id)
    if not row:raise HTTPException(404,'Assegnatario non trovato')
    return row

@router.get('/bcc/{kind}/{target_id}')
def get_bcc(kind:str,target_id:str,user:User=Depends(only_admin),db:Session=Depends(get_db)):
    return {'allow_bcc':target(db,kind,target_id).allow_bcc}

@router.put('/bcc/{kind}/{target_id}')
def set_bcc(kind:str,target_id:str,data:BccPolicy,request:Request,user:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=target(db,kind,target_id);row.allow_bcc=data.allow_bcc
    audit(db,'composition.bcc_policy',user,request=request,mailbox_id=target_id if kind=='mailbox' else None,details={'kind':kind,'target_id':target_id,'allow_bcc':data.allow_bcc});db.commit()
    return {'allow_bcc':row.allow_bcc}


from typing import Literal
from pydantic import Field
from sqlalchemy import select,delete
from app.dependencies import current_user,need_mailbox,may_reply,mailbox_permissions
from app.models import MailSignature,PlatformExtras,SignatureAudience
from app.services.signatures import available_query,personal_allowed,normalize_signature,validate_template

class AudienceIn(BaseModel):
    scope:Literal['user','group']
    principal_id:str=Field(min_length=1,max_length=36)

class SignatureIn(BaseModel):
    name:str=Field(min_length=1,max_length=120)
    format:Literal['text','html']='text'
    body:str=Field(min_length=1,max_length=16000)
    restricted:bool|None=None
    audiences:list[AudienceIn]|None=Field(default=None,max_length=100)

class SignaturePolicy(BaseModel):
    allow_personal_signatures:bool


def signature_out(row):
    return {'id':row.id,'name':row.name,'format':row.format,'body':row.body,'personal':row.personal}

@router.get('/signatures/policy')
def signature_policy(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return {'allow_personal_signatures':personal_allowed(db)}

@router.put('/signatures/policy')
def set_signature_policy(data:SignaturePolicy,request:Request,user:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=db.get(PlatformExtras,1)
    if not row:row=PlatformExtras(id=1);db.add(row)
    row.allow_personal_signatures=data.allow_personal_signatures
    audit(db,'signature.policy',user,request=request,details={'allowed':data.allow_personal_signatures});db.commit()
    return {'allow_personal_signatures':row.allow_personal_signatures}

@router.get('/signatures/available/{box_id}')
def available_signatures(box_id:str,user:User=Depends(current_user),db:Session=Depends(get_db)):
    box=need_mailbox(db,user,box_id)
    if not (mailbox_permissions(db,user,box)[1] or may_reply(db,user,box)):raise HTTPException(403,'Firma non disponibile')
    from app.services.signatures import signature_selection
    forced=signature_selection(db,user,box)['forced_id']
    query=available_query(db,user,box,forced)
    if forced:query=query.where(MailSignature.id==forced)
    return [signature_out(r) for r in sorted(db.scalars(query.order_by(MailSignature.id).limit(250)),key=lambda r:(r.name.casefold(),r.id))]


def scoped(db,user,kind,target_id):
    if kind=='personal':
        if target_id!=user.id or not personal_allowed(db):raise HTTPException(403,'Firme personali non abilitate')
        return MailSignature.user_id==user.id,MailSignature.personal.is_(True)
    if kind=='mailbox':need_mailbox(db,user,target_id,'manage')
    elif user.role!='admin':raise HTTPException(403,'Amministratore richiesto')
    target(db,kind,target_id)
    column={'user':MailSignature.user_id,'group':MailSignature.group_id,'mailbox':MailSignature.mailbox_id}[kind]
    return column==target_id,MailSignature.personal.is_(False)

def management_signature(db,row):
    audiences=[]
    for a in db.scalars(select(SignatureAudience).where(SignatureAudience.signature_id==row.id)):
        principal=db.get(User if a.scope=='user' else AccessGroup,a.principal_id)
        audiences.append({'scope':a.scope,'principal_id':a.principal_id,'name':(getattr(principal,'username',None) or getattr(principal,'name',None) or a.principal_id)})
    return {**signature_out(row),'restricted':row.restricted,'audiences':audiences}


def eligible_principal(db,box,scope,pid):
    from app.services.installation import mode
    from app.models import GroupMailboxGrant
    if scope=='group' and mode(db)=='private':raise HTTPException(403,'Funzione disponibile solo in modalità aziendale')
    principal=target(db,scope,pid)
    if principal.retired_at or not principal.active or getattr(principal,'admin_disabled',False):raise HTTPException(409,'Assegnatario non disponibile')
    if scope=='user' and not (mailbox_permissions(db,principal,box)[1] or may_reply(db,principal,box)):raise HTTPException(403,'Firma non disponibile')
    if scope=='group':
        grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==pid,GroupMailboxGrant.mailbox_id==box.id))
        if not grant or not (grant.can_send or grant.can_manage or grant.can_reply_only):raise HTTPException(403,'Firma non disponibile')


def update_audience(db,row,kind,data):
    if data.restricted is None and data.audiences is None:return
    if kind!='mailbox' or data.restricted is None or data.audiences is None:raise HTTPException(422,'Distribuzione firma non valida')
    pairs={(a.scope,a.principal_id) for a in data.audiences}
    if len(pairs)!=len(data.audiences) or (not data.restricted and pairs):raise HTTPException(422,'Distribuzione firma non valida')
    box=db.get(Mailbox,row.mailbox_id)
    for scope,pid in pairs:eligible_principal(db,box,scope,pid)
    row.restricted=data.restricted
    db.execute(delete(SignatureAudience).where(SignatureAudience.signature_id==row.id))
    for scope,pid in sorted(pairs):db.add(SignatureAudience(signature_id=row.id,scope=scope,principal_id=pid))

@router.get('/signatures/{kind}/{target_id}')
def list_signatures(kind:str,target_id:str,user:User=Depends(current_user),db:Session=Depends(get_db)):
    return [management_signature(db,r) for r in sorted(db.scalars(select(MailSignature).where(*scoped(db,user,kind,target_id)).order_by(MailSignature.id).limit(100)),key=lambda r:(r.name.casefold(),r.id))]

@router.post('/signatures/{kind}/{target_id}',status_code=201)
def create_signature(kind:str,target_id:str,data:SignatureIn,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    scope=scoped(db,user,kind,target_id)
    from sqlalchemy import func
    if db.scalar(select(func.count()).select_from(MailSignature).where(*scope))>=100:raise HTTPException(409,'Limite firme raggiunto')
    validate_template(data.format,data.body)
    body,_=normalize_signature(data.format,data.body)
    name=data.name.strip()
    if not name:raise HTTPException(422,'Nome firma obbligatorio')
    column='user_id' if kind=='personal' else kind+'_id'
    row=MailSignature(**{column:target_id},personal=kind=='personal',name=name,format=data.format,body=body)
    db.add(row);db.flush();update_audience(db,row,kind,data);audit(db,'signature.created',user,request=request,details={'signature_id':row.id,'scope':kind});db.commit()
    return management_signature(db,row)

@router.put('/signatures/{kind}/{target_id}/{signature_id}')
def update_signature(kind:str,target_id:str,signature_id:str,data:SignatureIn,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.scalar(select(MailSignature).where(*scoped(db,user,kind,target_id),MailSignature.id==signature_id).with_for_update())
    if not row:raise HTTPException(404,'Firma non trovata')
    if not data.name.strip():raise HTTPException(422,'Nome firma obbligatorio')
    validate_template(data.format,data.body)
    row.body,_=normalize_signature(data.format,data.body);row.name=data.name.strip();row.format=data.format
    update_audience(db,row,kind,data)
    audit(db,'signature.updated',user,request=request,details={'signature_id':row.id,'restricted':row.restricted});db.commit();return management_signature(db,row)

@router.delete('/signatures/{kind}/{target_id}/{signature_id}')
def delete_signature(kind:str,target_id:str,signature_id:str,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.scalar(select(MailSignature).where(*scoped(db,user,kind,target_id),MailSignature.id==signature_id))
    if not row:raise HTTPException(404,'Firma non trovata')
    from app.models import SignatureBinding
    if db.scalar(select(SignatureBinding.signature_id).where(SignatureBinding.signature_id==row.id,SignatureBinding.scope!='default').limit(1)):raise HTTPException(409,'Rimuovere prima la firma obbligatoria')
    audit(db,'signature.deleted',user,request=request,details={'signature_id':row.id});db.delete(row);db.commit();return {'ok':True}


class BodyPreviewIn(BaseModel):
    mailbox_id:str
    body:str=Field(default='',max_length=200000)
    body_html:str|None=Field(default=None,max_length=200000)
    signature_id:str|None=Field(default=None,max_length=36)


@router.post('/preview')
def body_preview(data:BodyPreviewIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    from app.services.signatures import selected_signature,rendered_body,text_as_html
    from app.services.html_preview import sanitize_html
    box=need_mailbox(db,user,data.mailbox_id)
    if not (mailbox_permissions(db,user,box)[1] or may_reply(db,user,box)):
        raise HTTPException(403,'Invio PEC non autorizzato')
    text,html=rendered_body(data.body,selected_signature(db,user,box,data.signature_id),data.body_html,user=user)
    return {'body_text':text,'body_html':sanitize_html(html if html is not None else text_as_html(text),allow_links=False)}


class BindingIn(BaseModel):
    signature_id:str|None=Field(default=None,max_length=36)

@router.get('/signature-selection/{box_id}')
def selection(box_id:str,user:User=Depends(current_user),db:Session=Depends(get_db)):
    from app.services.signatures import signature_selection
    box=need_mailbox(db,user,box_id)
    if not (mailbox_permissions(db,user,box)[1] or may_reply(db,user,box)):raise HTTPException(403,'Firma non disponibile')
    return signature_selection(db,user,box)

@router.put('/signature-selection/{box_id}')
def default_signature(box_id:str,data:BindingIn,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    from app.models import SignatureBinding
    # Check authorization before locking, then re-evaluate current policy under the mailbox lock.
    need_mailbox(db,user,box_id)
    db.scalar(select(Mailbox).where(Mailbox.id==box_id).with_for_update())
    current=selection(box_id,user,db);box=db.get(Mailbox,box_id)
    if current['forced_id']:raise HTTPException(403,'Firma obbligatoria per questa casella')
    if data.signature_id and not db.scalar(available_query(db,user,box).where(MailSignature.id==data.signature_id)):raise HTTPException(403,'Firma non disponibile')
    key=(box_id,'default',user.id);row=db.get(SignatureBinding,key)
    if data.signature_id:
        if not row:row=SignatureBinding(mailbox_id=box_id,scope='default',principal_id=user.id);db.add(row)
        row.signature_id=data.signature_id
    elif row:db.delete(row)
    audit(db,'signature.default_updated',user,request=request,mailbox_id=box_id);db.commit();return selection(box_id,user,db)

@router.get('/signature-bindings/{box_id}')
def bindings(box_id:str,user:User=Depends(current_user),db:Session=Depends(get_db)):
    from app.models import SignatureBinding
    need_mailbox(db,user,box_id,'manage')
    result=[]
    for row in db.scalars(select(SignatureBinding).where(SignatureBinding.mailbox_id==box_id,SignatureBinding.scope!='default')):
        principal=db.get(User if row.scope=='user' else AccessGroup,row.principal_id) if row.scope!='all' else None
        result.append({'scope':row.scope,'principal_id':row.principal_id,'name':(getattr(principal,'email',None) or getattr(principal,'name',None)) if principal else None,'signature_id':row.signature_id})
    return result

@router.put('/signature-bindings/{box_id}/{scope}/{principal_id}')
def set_binding(box_id:str,scope:Literal['all','user','group'],principal_id:str,data:BindingIn,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    from app.models import SignatureBinding
    from app.services.installation import mode
    box=need_mailbox(db,user,box_id,'manage')
    db.scalar(select(Mailbox).where(Mailbox.id==box_id).with_for_update())
    if scope=='all':
        if principal_id!='*':raise HTTPException(422,'Tipo assegnatario non valido')
    elif data.signature_id:
        if scope=='group' and mode(db)=='private':raise HTTPException(403,'Funzione disponibile solo in modalità aziendale')
        principal=target(db,scope,principal_id)
        if principal.retired_at or not principal.active:raise HTTPException(409,'Assegnatario non disponibile')
        if scope=='user' and not (mailbox_permissions(db,principal,box)[1] or may_reply(db,principal,box)):raise HTTPException(403,'Firma non disponibile')
        if scope=='group':
            from app.models import GroupMailboxGrant
            grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==principal_id,GroupMailboxGrant.mailbox_id==box_id))
            if not grant or not (grant.can_send or grant.can_manage or grant.can_reply_only):raise HTTPException(403,'Firma non disponibile')
    row=db.get(SignatureBinding,(box_id,scope,principal_id))
    if data.signature_id:
        signature=db.get(MailSignature,data.signature_id)
        if not signature or signature.mailbox_id!=box_id or signature.personal:raise HTTPException(422,'Selezionare una firma della casella')
        if not row:row=SignatureBinding(mailbox_id=box_id,scope=scope,principal_id=principal_id);db.add(row)
        row.signature_id=data.signature_id
    elif row:db.delete(row)
    audit(db,'signature.binding_updated',user,request=request,mailbox_id=box_id,details={'scope':scope,'principal_id':principal_id,'signature_id':data.signature_id});db.commit();return bindings(box_id,user,db)
