"""Separate live principals from retained audit identities, atomically.
Private bindings intentionally reserve the old archive; they are not transferable.
"""
from sqlalchemy import select,update,delete
from fastapi import HTTPException
from app.models import (User,Message,MessageAssignee,MailboxGrant,GroupMember,MailSignature,Contact,Draft,DraftAttachment,MessageRead,OperatorAcknowledgement,Notification,Passkey,MailboxEmailPreference,UserEmailPreference,EmailOutbox,LoginChallenge,Session,MessageReplyLease,AssignmentRule,BulkCampaign,BrowserPushSubscription)
from app.services.ldap_cache import clear_cache

def scrub(db,user):
    uid=user.id
    if not user.retired_at or user.active:raise HTTPException(409,'Utente ancora attivo')
    if (db.scalar(select(MessageReplyLease.message_id).where(MessageReplyLease.user_id==uid,MessageReplyLease.sending.is_(True)).limit(1)) or
        db.scalar(select(Draft.id).where(Draft.owner_id==uid,Draft.status=='sending').limit(1)) or
        db.scalar(select(BulkCampaign.id).where(BulkCampaign.created_by_id==uid,BulkCampaign.status.in_(['queued','running','sending','scheduled'])).limit(1))):
        raise HTTPException(409,'Invii in corso: attendere il completamento prima di eliminare l’utente')
    # Never reuse UUIDs, never rewrite sealed historical events.
    if not user.retired_email:user.retired_email=user.email
    user.username='retired-'+uid;user.email='retired-'+uid+'@retired.invalid'
    user.password_hash='';user.totp_secret_encrypted=None;user.totp_last_counter=None
    user.profile={};user.personal_palette=None;user.admin_disabled=True;clear_cache(user)
    for model in (MessageAssignee,GroupMember,MessageRead,OperatorAcknowledgement,Notification,Passkey,MailboxEmailPreference,UserEmailPreference,BrowserPushSubscription,LoginChallenge,Session,MessageReplyLease):
        db.execute(delete(model).where(model.user_id==uid))
    db.execute(delete(LoginChallenge).where(LoginChallenge.target_user_id==uid))
    db.execute(delete(MailboxGrant).where(MailboxGrant.user_id==uid,MailboxGrant.private_binding.is_(False)))
    db.execute(update(Message).where(Message.assigned_to_user_id==uid).values(assigned_to_user_id=None))
    db.execute(update(AssignmentRule).where(AssignmentRule.assign_user_id==uid).values(assign_user_id=None,active=False))
    db.execute(update(Draft).where(Draft.owner_id==uid).values(shared_group_id=None))
    # Preserve completed/uncertain SMTP evidence, revoke draft access. Files remain for explicit GC.
    db.execute(delete(DraftAttachment).where(DraftAttachment.draft_id.in_(select(Draft.id).where(Draft.owner_id==uid,Draft.status=='draft'))))
    db.execute(delete(Draft).where(Draft.owner_id==uid,Draft.status=='draft'))
    db.execute(update(Draft).where(Draft.signature_id.in_(select(MailSignature.id).where(MailSignature.user_id==uid))).values(signature_id=None))
    from app.models import SignatureBinding
    db.execute(delete(SignatureBinding).where(SignatureBinding.scope.in_(['user','default']),SignatureBinding.principal_id==uid))
    db.execute(delete(MailSignature).where(MailSignature.user_id==uid))
    db.execute(delete(Contact).where(Contact.owner_id==uid))
    db.execute(update(EmailOutbox).where(EmailOutbox.user_id==uid,EmailOutbox.status=='pending').values(status='suppressed',body=''))
    from app.models import ApiToken
    db.execute(update(ApiToken).where(ApiToken.created_by_id==uid,ApiToken.revoked_at.is_(None)).values(revoked_at=user.retired_at))
    db.flush()
