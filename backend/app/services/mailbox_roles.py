"""Reusable mailbox roles. Persist effective grant bits to keep all ACL queries consistent.
Role edits lock the template row and update linked user/group grants in one transaction.
Never confer global administrator authority or bypass controlled-message assignment.
"""
from fastapi import HTTPException
from sqlalchemy import select, update
from app.models import MailboxRole, MailboxGrant, GroupMailboxGrant

RIGHTS = ('can_read','can_send','can_manage','can_bulk_send','can_download','can_workflow','can_reply_only','can_claim_unassigned')
PRESETS = {
    'builtin-readonly': {'name':'Read Only','can_read':True,'can_send':False,'can_manage':False,'can_bulk_send':False,'can_download':True,'can_workflow':False},
    'builtin-readwrite': {'name':'Read/Write','can_read':True,'can_send':True,'can_manage':False,'can_bulk_send':False,'can_download':True,'can_workflow':True},
    'builtin-manager': {'name':'PEC Manager','can_read':True,'can_send':True,'can_manage':True,'can_bulk_send':False,'can_download':True,'can_workflow':True},
}

for preset in PRESETS.values():
    preset.update(can_reply_only=False,can_claim_unassigned=False)

def normalize(data):
    rights = {key:bool(data.get(key,False)) for key in RIGHTS}
    if rights['can_reply_only'] and (rights['can_send'] or rights['can_manage'] or rights['can_bulk_send']):
        raise HTTPException(422,'Invio completo e sola risposta sono incompatibili')
    if (rights['can_reply_only'] or rights['can_claim_unassigned']) and not rights['can_read']:
        raise HTTPException(422,'Sola risposta e presa in carico richiedono lettura')
    if rights['can_manage']:
        rights['can_read']=rights['can_send']=True
    if rights['can_bulk_send'] and not rights['can_send']:
        raise HTTPException(422,'Invii massivi richiedono il permesso di invio')
    if (rights['can_download'] or rights['can_workflow']) and not rights['can_read']:
        raise HTTPException(422,'Download e gestione stati richiedono il permesso di lettura')
    return rights


def role_out(role):
    return {'id':role.id,'name':role.name,'builtin':role.id in PRESETS,**{k:getattr(role,k) for k in RIGHTS}}


def apply_grant(db, grant, payload):
    fields=payload.model_fields_set
    role_id=payload.role_id if 'role_id' in fields else getattr(grant,'role_id',None)
    if role_id:
        role=db.scalar(select(MailboxRole).where(MailboxRole.id==role_id).with_for_update())
        if role_id in PRESETS:
            data=PRESETS[role_id]
            # create_all test databases lack migration seed rows; production seeds in Alembic.
            if not role:
                role=MailboxRole(id=role_id,name=data['name'],**normalize(data));db.add(role);db.flush()
        else:
            if not role: raise HTTPException(404,'Ruolo PEC non trovato')
            data=role_out(role)
        grant.role_id=role_id
        for key,value in normalize(data).items(): setattr(grant,key,value)
        return
    grant.role_id=None
    grant.can_read,grant.can_send,grant.can_manage=payload.can_read,payload.can_send,payload.can_manage
    for key in ('can_bulk_send','can_download','can_workflow','can_reply_only','can_claim_unassigned'):
        if key in fields and (key!='can_bulk_send' or getattr(payload,key) is not None): setattr(grant,key,getattr(payload,key))
    if grant.can_bulk_send is None: grant.can_bulk_send=False
    if grant.can_reply_only and (grant.can_send or grant.can_manage or grant.can_bulk_send):
        raise HTTPException(422,'Invio completo e sola risposta sono incompatibili')
    if (grant.can_reply_only or grant.can_claim_unassigned) and not grant.can_read:
        raise HTTPException(422,'Sola risposta e presa in carico richiedono lettura')
    # Preserve legacy inherited privileges when nullable fields are absent.


def refresh_linked_grants(db, role):
    values={key:getattr(role,key) for key in RIGHTS}
    for model in (MailboxGrant,GroupMailboxGrant):
        db.execute(update(model).where(model.role_id==role.id).values(**values))
