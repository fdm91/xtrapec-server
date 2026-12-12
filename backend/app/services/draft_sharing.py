"""Group draft visibility cannot grant access to the underlying PEC."""
from sqlalchemy import select,or_
from fastapi import HTTPException
from app.models import AccessGroup,GroupMember,GroupMailboxGrant,MessageGroupAssignee,Message,Mailbox,MessageReplyLease
from app.dependencies import mailbox_permissions,may_reply


def eligible_groups(db,user,box,msg):
    from app.services.installation import mode
    if mode(db) == 'private':return []
    if not box or not msg or not box.active or msg.mailbox_id!=box.id:return []
    q=select(AccessGroup).join(GroupMember,GroupMember.group_id==AccessGroup.id).join(GroupMailboxGrant,GroupMailboxGrant.group_id==AccessGroup.id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True),GroupMailboxGrant.mailbox_id==box.id,or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)))
    if box.mode=='controlled':q=q.where(or_(GroupMailboxGrant.can_manage.is_(True),AccessGroup.id.in_(select(MessageGroupAssignee.group_id).where(MessageGroupAssignee.message_id==msg.id))))
    return list(db.scalars(q.order_by(AccessGroup.name,AccessGroup.id)))


def check_share(db,user,box,msg,group_id):
    if group_id and group_id not in {g.id for g in eligible_groups(db,user,box,msg)}:raise HTTPException(403,'Condivisione bozza non autorizzata')


def can_edit(db,user,box,draft):
    return may_reply(db,user,box) if draft.reply_message_id else mailbox_permissions(db,user,box)[1]


def require_attachment_edit(db,user,request,draft):
    box=db.get(Mailbox,draft.mailbox_id)
    if not can_edit(db,user,box,draft):raise HTTPException(403,'Modifica bozza non autorizzata')
    if draft.reply_message_id:
        from app.services.reply_leases import authorize_origin,owns,active_lease
        msg=authorize_origin(db,user,box,draft.reply_message_id)
        lease=db.get(MessageReplyLease,msg.id,populate_existing=True)
        token=request.headers.get('X-XtraPEC-Reply-Lease','')
        if not owns(db,lease,user,request,token) or lease.sending or not active_lease(db,lease):raise HTTPException(409,'Blocco risposta non più valido')
