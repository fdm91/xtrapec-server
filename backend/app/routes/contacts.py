"""Private contacts plus explicitly enabled, admin-maintained shared directory."""
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user, only_admin, mailbox_permissions
from app.models import Mailbox
from app.models import Contact, SharedContact, IntegrationSettings, User
from app.schemas import ContactIn, ContactUpdate
from app.services.auditing import audit

router = APIRouter(prefix='/contacts', tags=['Contacts'])


def out(item):
    return {key: getattr(item, key) for key in ('id', 'name', 'email', 'company', 'phone', 'notes')}


def shared_enabled(db):
    from app.services.installation import mode
    if mode(db)=='private':return False
    row = db.get(IntegrationSettings, 1)
    return bool(row and row.shared_contacts_enabled)


def may_manage_shared(db, user):
    from app.services.installation import mode
    if mode(db)=='private':return False
    if user.role == 'admin':
        return True
    # A manager is a user with effective manage on at least one active mailbox.
    # Personal address books remain strictly owner-scoped.
    return bool(shared_enabled(db) and any(mailbox_permissions(db, user, box)[2]
                    for box in db.scalars(select(Mailbox).where(Mailbox.active.is_(True)))))


def shared_editor(user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    if not may_manage_shared(db, user):
        raise HTTPException(403, 'Gestione rubrica condivisa non consentita')
    return user


@router.get('/shared-settings')
def get_shared_settings(user: User = Depends(current_user),db: OrmSession=Depends(get_db)):
    return {'enabled':shared_enabled(db), 'can_manage':may_manage_shared(db,user)}


class SharedSettingsIn(BaseModel):
    enabled: bool


@router.put('/shared-settings')
def put_shared_settings(data: SharedSettingsIn, request: Request, admin: User=Depends(only_admin),db: OrmSession=Depends(get_db)):
    row=db.get(IntegrationSettings,1)
    if row is None:
        row=IntegrationSettings(id=1);db.add(row)
    row.shared_contacts_enabled=data.enabled
    audit(db,'contact.shared_settings',admin,request=request,details={'enabled':data.enabled})
    db.commit()
    return {'enabled':data.enabled}


@router.get('')
def list_contacts(q: str = '', paginated: bool = False,
                  offset: int = Query(default=0, ge=0), limit: int = Query(default=25, ge=1, le=250),
                  user: User = Depends(current_user), db: OrmSession = Depends(get_db), scope: str = 'personal'):
    if scope not in ('personal','shared','all'):
        raise HTTPException(422,'Rubrica non valida')
    from app.services.installation import mode
    if scope == 'shared' and (mode(db)=='private' or not (shared_enabled(db) or user.role=='admin')):
        raise HTTPException(403,'Rubrica condivisa disabilitata')
    model = SharedContact if scope=='shared' else Contact
    query = select(model)
    if model is Contact: query=query.where(Contact.owner_id==user.id)
    term = q.strip()[:120]
    if term:
        pattern = '%' + term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
        query = query.where(or_(model.name.ilike(pattern, escape='\\'),
                                model.email.ilike(pattern, escape='\\'),
                                model.company.ilike(pattern, escape='\\')))
    if scope=='all':
        # Bounded autocomplete, personal entries take precedence. No private owner leakage.
        private=list(db.scalars(query.order_by(Contact.name, Contact.email).limit(min(limit,100))))
        results={x.email:out(x) for x in private}
        if shared_enabled(db):
            sq=select(SharedContact)
            if term: sq=sq.where(or_(SharedContact.name.ilike(pattern,escape='\\'),SharedContact.email.ilike(pattern,escape='\\'),SharedContact.company.ilike(pattern,escape='\\')))
            for x in db.scalars(sq.order_by(SharedContact.name,SharedContact.email).limit(min(limit,100))):
                results.setdefault(x.email,out(x))
        return list(results.values())[:min(limit,100)]
    if not paginated:
        return [out(x) for x in db.scalars(query.order_by(model.name, model.email).limit(1000))]
    count = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(model.name, model.email).offset(min(offset, 100000)).limit(limit))
    return {'total': count, 'items': [out(x) for x in rows]}


class ContactResolveIn(BaseModel):
    emails: list[str] = Field(max_length=250)


def matching_contacts(db, user, data):
    """Exact address matching with the same visibility and precedence for names and cards."""
    emails = {str(value).strip().lower() for value in data.emails if value.strip()}
    if not emails:
        return {}
    if any(len(email) > 254 for email in emails):
        raise HTTPException(422, 'Email contatto non valido')
    matches = db.scalars(select(Contact).where(Contact.owner_id == user.id,
                                                Contact.email.in_(emails))).all()
    result={}
    if shared_enabled(db):
        result.update({row.email:row for row in db.scalars(select(SharedContact).where(SharedContact.email.in_(emails)))})
    result.update({row.email: row for row in matches})
    return result


@router.post('/resolve')
def resolve_contact_names(data: ContactResolveIn, user: User = Depends(current_user),
                          db: OrmSession = Depends(get_db)):
    return {email: row.name for email, row in matching_contacts(db, user, data).items()}


@router.post('/details')
def resolve_contact_details(data: ContactResolveIn, user: User = Depends(current_user),
                            db: OrmSession = Depends(get_db)):
    return {email: out(row) for email, row in matching_contacts(db, user, data).items()}


@router.post('', status_code=201)
def create_contact(data: ContactIn, request: Request, user: User = Depends(current_user),
                   db: OrmSession = Depends(get_db)):
    contact = Contact(owner_id=user.id, **{**data.model_dump(), 'email': str(data.email).strip().lower()})
    db.add(contact)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Contatto gia presente in rubrica')
    audit(db, 'contact.created', user, request=request, details={'contact_id': contact.id})
    db.commit()
    return out(contact)


def owned(db, id, user):
    item = db.get(Contact, id)
    if not item or item.owner_id != user.id:
        raise HTTPException(404, 'Contatto non trovato')
    return item


@router.patch('/{contact_id}')
def update_contact(contact_id: str, data: ContactUpdate, request: Request,
                   user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    item = owned(db, contact_id, user)
    changed = data.model_dump(exclude_unset=True)
    for key, value in changed.items():
        if value is not None:
            setattr(item, key, str(value).strip().lower() if key == 'email' else value)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Indirizzo gia presente')
    audit(db, 'contact.updated', user, request=request, details={'contact_id': item.id,
                                                                  'fields': sorted(changed)})
    db.commit()
    return out(item)


@router.delete('/{contact_id}')
def delete_contact(contact_id: str, request: Request, user: User = Depends(current_user),
                   db: OrmSession = Depends(get_db)):
    item = owned(db, contact_id, user)
    db.delete(item)
    audit(db, 'contact.deleted', user, request=request, details={'contact_id': contact_id})
    db.commit()
    return {'ok': True}


@router.post('/shared',status_code=201)
def create_shared(data: ContactIn,request: Request,admin: User=Depends(shared_editor),db: OrmSession=Depends(get_db)):
    item=SharedContact(**{**data.model_dump(),'email':str(data.email).strip().lower()})
    db.add(item)
    try: db.flush()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Contatto gia presente in rubrica')
    audit(db,'contact.shared_created',admin,request=request,details={'contact_id':item.id});db.commit()
    return out(item)


@router.patch('/shared/{contact_id}')
def update_shared(contact_id:str,data:ContactUpdate,request:Request,admin:User=Depends(shared_editor),db:OrmSession=Depends(get_db)):
    item=db.get(SharedContact,contact_id)
    if not item: raise HTTPException(404,'Contatto non trovato')
    for key,value in data.model_dump(exclude_unset=True).items():
        if value is not None: setattr(item,key,str(value).strip().lower() if key=='email' else value)
    try: db.flush()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Indirizzo gia presente')
    audit(db,'contact.shared_updated',admin,request=request,details={'contact_id':item.id});db.commit()
    return out(item)


@router.delete('/shared/{contact_id}')
def delete_shared(contact_id:str,request:Request,admin:User=Depends(shared_editor),db:OrmSession=Depends(get_db)):
    item=db.get(SharedContact,contact_id)
    if not item: raise HTTPException(404,'Contatto non trovato')
    db.delete(item);audit(db,'contact.shared_deleted',admin,request=request,details={'contact_id':contact_id});db.commit()
    return {'ok':True}
