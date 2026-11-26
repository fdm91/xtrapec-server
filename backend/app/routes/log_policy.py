"""Admin-only audit retention and remote log collector configuration."""
from datetime import datetime, timezone
import ipaddress
import re
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin
from app.models import LogPolicy, User
from app.services.auditing import audit
from app.services.log_delivery import health,pending_count,target,connection,policy_lock

router=APIRouter(prefix='/log-policy',tags=['Audit logging'])

class Settings(BaseModel):
    model_config=ConfigDict(extra='forbid')
    retention_days:int=Field(0,ge=0,le=36500)
    enabled:bool=False
    host:str=Field('',max_length=253)
    port:int=Field(6514,ge=1,le=65535)
    transport:Literal['tls','tcp']='tls'
    @model_validator(mode='after')
    def validate_policy(self):
        if self.retention_days and self.retention_days<184:raise ValueError('Retention must be zero or at least 184 days')
        self.host=self.host.strip()
        if self.enabled and not self.host:raise ValueError('Syslog host required')
        if self.host:
            try:ipaddress.ip_address(self.host)
            except ValueError:
                if not all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',part) for part in self.host.split('.')):raise ValueError('Invalid syslog host')
        return self

@router.get('')
def read(admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=db.get(LogPolicy,1)
    return Settings(**{k:getattr(row,k) for k in Settings.model_fields}) if row else Settings()

@router.put('')
def save(data:Settings,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=db.scalar(select(LogPolicy).where(LogPolicy.id==1).with_for_update())
    policy_lock(db,exclusive=True)
    # Re-read under the advisory lock, including the initial empty singleton case.
    row=db.scalar(select(LogPolicy).where(LogPolicy.id==1).with_for_update().execution_options(populate_existing=True))
    if row and target(row)!=target(data) and pending_count(db):raise HTTPException(409,'Esistono log in attesa: completare l’invio prima di cambiare destinazione.')
    if not row:row=LogPolicy(id=1);db.add(row)
    changed=not row.host or target(row)!=target(data) or row.enabled!=data.enabled
    before=row.retention_days or 0
    for key,value in data.model_dump().items():setattr(row,key,value)
    if changed:row.last_check_at=None;row.last_sent_at=None;row.last_error=None
    db.flush()
    audit(db,'audit.log_policy_changed',admin,request=request,details={'old_retention_days':before,'retention_days':data.retention_days,'enabled':data.enabled,'transport':data.transport})
    db.commit();return data

@router.post('/test')
def test_connection(data:Settings,admin:User=Depends(only_admin)):
    if not data.enabled:raise HTTPException(422,'Abilitare l’invio syslog per verificare la connessione.')
    try:
        with connection(data):pass
        return {'connected':True,'checked_at':datetime.now(timezone.utc)}
    except Exception as exc:return {'connected':False,'checked_at':datetime.now(timezone.utc),'error':type(exc).__name__}
