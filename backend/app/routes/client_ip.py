from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,Field,field_validator
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin
from app.models import ClientIPSettings,User
from app.services.client_ip import config,normalize_networks,resolve_client_ip
from app.services.auditing import audit

router=APIRouter(prefix='/client-ip',tags=['Client IP'])
class Settings(BaseModel):
    source:Literal['peer','xff','x-real-ip']='peer'
    trusted_proxies:list[str]=Field(default_factory=list,max_length=32)
    @field_validator('trusted_proxies')
    @classmethod
    def validate_networks(cls,v):return normalize_networks(v)

@router.get('/settings')
def read(admin:User=Depends(only_admin),db:Session=Depends(get_db)):return config(db)

@router.post('/test')
def test(data:Settings,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    return resolve_client_ip(request,db,data.model_dump())

@router.put('/settings')
def save(data:Settings,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    if data.source!='peer' and not data.trusted_proxies:raise HTTPException(422,'Configurare proxy attendibili')
    row=db.get(ClientIPSettings,1) or ClientIPSettings(id=1);db.add(row)
    row.source=data.source;row.trusted_proxies=data.trusted_proxies
    audit(db,'security.client_ip_settings',admin,request=request,details=data.model_dump());db.commit()
    return config(db)
