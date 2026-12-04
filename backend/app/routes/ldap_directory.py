"""Admin-only LDAP settings and explicit, auditable directory synchronization."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator, model_validator
import ipaddress
import re
from sqlalchemy import select, or_
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import only_admin
from app.models import LdapConfiguration, AccessGroup, GroupMember, User
from app.security import encrypt_secret
from app.services.auditing import audit
from app.services.ldap_directory import read_directory

router=APIRouter(prefix='/ldap',tags=['LDAP / LDAPS'])

class DirectorySettings(BaseModel):
    enabled: bool=False
    host: str=Field(min_length=1,max_length=253)
    secondary_host: str|None=Field(default=None,max_length=253)
    port: int=Field(default=636,ge=1,le=65535)
    transport: str=Field(default='ldaps',pattern='^(ldaps|starttls)$')
    bind_dn: str=Field(min_length=1,max_length=1000)
    bind_password: str|None=Field(default=None,max_length=1000)
    users_base_dn: str=Field(min_length=1,max_length=1000)
    groups_base_dn: str=Field(min_length=1,max_length=1000)
    users_scope: str=Field(default='subtree',pattern='^(base|level|subtree)$')
    groups_scope: str=Field(default='subtree',pattern='^(base|level|subtree)$')
    user_filter: str=Field(default='(objectClass=user)',max_length=1500)
    group_filter: str=Field(default='(objectClass=group)',max_length=1500)
    username_attribute: str=Field(default='sAMAccountName',pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$')
    first_name_attribute: str=Field(default='givenName',pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$')
    last_name_attribute: str=Field(default='sn',pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$')
    email_attribute: str=Field(default='mail',pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$')
    group_name_attribute: str=Field(default='cn',pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$')
    group_member_attribute: str=Field(default='member',pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$')
    sync_interval_minutes: int=Field(default=0,ge=0,le=10080)
    nested_groups_enabled: bool=False
    disable_missing_users: bool=False
    min_sync_users: int=Field(default=1,ge=1,le=20000)
    max_deletion_percent: int=Field(default=20,ge=0,le=100)
    cache_hours: int=Field(default=0,ge=0,le=24)
    profile_attribute_mapping: dict[str,str]=Field(default_factory=dict,max_length=25)

    @field_validator('host','secondary_host',mode='before')
    @classmethod
    def validate_host(cls,value):
        if value is None: return None
        if not isinstance(value,str): return value
        value=value.strip()
        if not value:return None
        try:
            ipaddress.ip_address(value)
            return value
        except ValueError:pass
        if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*',value):
            raise ValueError('Host LDAP non valido: usa un nome host o IP senza schema e porta')
        return value

    @model_validator(mode='after')
    def distinct_hosts(self):
        if self.secondary_host and self.secondary_host.casefold()==self.host.casefold():
            raise ValueError('Host LDAP secondario uguale al primario')
        return self

    @field_validator('profile_attribute_mapping')
    @classmethod
    def mapping_valid(cls,value):
        for key,attribute in value.items():
            if key not in {'phone','mobile','fiscal_code','birth_date','address'} and not re.fullmatch(r'custom\.[A-Za-z][A-Za-z0-9_.-]{0,63}',key):
                raise ValueError('Attributi personalizzati non validi')
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9-]{0,63}',attribute):raise ValueError('Attributo LDAP non valido')
            lower=attribute.lower()
            if any(fragment in lower for fragment in ('password','unicodepwd','admpwd','credential','secret','krbprincipalkey','privatekey','laps-')):
                raise ValueError('Attributo LDAP sensibile non consentito')
        return value


def safe_config(config):
    if not config: return {'configured':False,'enabled':False}
    return {'configured':True,**{k:getattr(config,k) for k in (
        'enabled','host','secondary_host','port','transport','bind_dn','users_base_dn','groups_base_dn',
        'users_scope','groups_scope','user_filter','group_filter','username_attribute','first_name_attribute',
        'last_name_attribute','email_attribute','group_name_attribute','group_member_attribute','sync_interval_minutes','nested_groups_enabled',
        'disable_missing_users','min_sync_users','max_deletion_percent',
        'last_sync_user_count','last_sync_at','last_sync_error','cache_hours','profile_attribute_mapping')},
        'bind_password_configured':bool(config.bind_password_encrypted)}

@router.get('/settings')
def get_settings(admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    return safe_config(db.get(LdapConfiguration,1))

@router.put('/settings')
def save_settings(payload:DirectorySettings,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    config=db.get(LdapConfiguration,1,with_for_update=True,populate_existing=True)
    if not config: config=LdapConfiguration(id=1);db.add(config)
    data=payload.model_dump(exclude={'bind_password'})
    # A beta20 client that omits the newly added field must not erase failover.
    if 'secondary_host' not in payload.model_fields_set:data.pop('secondary_host',None)
    if config.secondary_host and 'secondary_host' not in data and config.secondary_host.casefold()==payload.host.casefold():
        raise HTTPException(422,'Host LDAP secondario uguale al primario')
    for key,val in data.items(): setattr(config,key,val)
    if payload.bind_password is not None:
        if not payload.bind_password: raise HTTPException(422,'Password bind LDAP vuota')
        config.bind_password_encrypted=encrypt_secret(payload.bind_password)
    if config.enabled and not config.bind_password_encrypted: raise HTTPException(422,'Password bind LDAP richiesta')
    from sqlalchemy import update
    db.execute(update(User).where(User.account_source=='ldap').values(ldap_cache_hash=None,ldap_cache_expires_at=None))
    audit(db,'ldap.settings_changed',admin,request=request,details={'changed_fields':sorted(data)})
    db.commit()
    return safe_config(config)

@router.post('/test')
def test_connection(request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    config=db.get(LdapConfiguration,1)
    if not config or not config.bind_password_encrypted:
        raise HTTPException(409,'Salvare la configurazione LDAP prima del test')
    from app.services.ldap_directory import connection
    try:
        conn=connection(config)
        try:
            if not conn.bound:raise ValueError('BindFailed')
        finally:conn.unbind()
    except Exception as exc:
        audit(db,'ldap.test_failed',admin,request=request,details={'error_type':type(exc).__name__})
        db.commit()
        raise HTTPException(502,'Test connessione LDAP non riuscito') from None
    audit(db,'ldap.test_succeeded',admin,request=request)
    db.commit()
    return {'ok':True}


@router.post('/sync')
def sync_directory(request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    config=db.get(LdapConfiguration,1)
    if not config or not config.enabled: raise HTTPException(409,'LDAP non configurato o disabilitato')
    from app.services.ldap_sync import configuration_snapshot,lock_current_configuration,StaleDirectorySnapshot,reconcile_directory
    snapshot=configuration_snapshot(config)
    try: directory_users,directory_groups=read_directory(config)
    except Exception as exc:
        audit(db,'ldap.sync_failed',admin,request=request,details={'error_type':type(exc).__name__})
        db.commit()
        raise HTTPException(502,'Sincronizzazione LDAP non riuscita') from None
    if not directory_users: raise HTTPException(409,'Ricerca LDAP senza utenti: sincronizzazione annullata')
    try:
        config=lock_current_configuration(db,snapshot)
        return reconcile_directory(db, config, directory_users, directory_groups, actor=admin, request=request)
    except StaleDirectorySnapshot:
        db.rollback()
        raise HTTPException(409,'Configurazione LDAP o sincronizzazione cambiata: ripetere la ricerca') from None
    except Exception as exc:
        db.rollback()
        audit(db,'ldap.sync_failed',admin,request=request,details={'error_type':type(exc).__name__})
        db.commit()
        if isinstance(exc,ValueError):raise HTTPException(409,'Riconciliazione LDAP bloccata dalle soglie di sicurezza') from None
        raise HTTPException(502,'Sincronizzazione LDAP non riuscita') from None
