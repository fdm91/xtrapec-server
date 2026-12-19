from fastapi import APIRouter,Depends,Request
from pydantic import BaseModel,ConfigDict,Field,field_validator
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin
from app.models import PlatformExtras,User
from app.services.auditing import audit
from app.services.reputation import normalize_list,evaluate_sender,SpamPolicy,score_mail

router=APIRouter(prefix='/platform-extras',tags=['Platform extras'])
class Settings(BaseModel):
    spam_policy:SpamPolicy=Field(default_factory=SpamPolicy)
    reputation_enabled:bool=False
    reputation_allow:list[str]=Field(default_factory=list,max_length=500)
    reputation_block:list[str]=Field(default_factory=list,max_length=500)
    model_config=ConfigDict(extra="forbid")
    @field_validator('reputation_allow','reputation_block')
    @classmethod
    def lists(cls,v):return normalize_list(v)
@router.get('')
def read(admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=db.get(PlatformExtras,1)
    return Settings(**{k:getattr(row,k) for k in Settings.model_fields if getattr(row,k) is not None}) if row else Settings()

@router.put('')
def save(data:Settings,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=db.get(PlatformExtras,1) or PlatformExtras(id=1)
    for k,v in data.model_dump().items():setattr(row,k,v)
    db.add(row);audit(db,'platform_extras.settings_changed',admin,request=request,details={'reputation_enabled':data.reputation_enabled,'allow_count':len(data.reputation_allow),'block_count':len(data.reputation_block)});db.commit();return data


class ReputationTest(Settings):
    subject:str=Field(default='', max_length=4096)
    body:str=Field(default='', max_length=65536)
    reply_to:str=Field(default='', max_length=254)
    sender:str=Field(min_length=1,max_length=254)

@router.post('/reputation-test')
def test_reputation(data:ReputationTest,admin:User=Depends(only_admin)):
    # Tests draft values without saving, changing a message or contacting a provider.
    if not data.reputation_enabled:return {'decision':'disabled','match':None}
    result = evaluate_sender(data.sender,data.reputation_allow,data.reputation_block)
    if data.spam_policy.scoring and result['decision']=='neutral':
        return score_mail(data.spam_policy, data.sender, data.subject, data.body, reply_to=data.reply_to)
    return result


from app.services import mobile_push_relay as relay
from app.config import get_settings
from pydantic import model_validator


class Gateway(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    enabled: bool = False
    gateway_url: str = Field(default='', max_length=300)
    project_id: str = Field(default='', max_length=30)
    app_id: str = Field(default='', max_length=110)
    client_api_key: str = Field(default='', max_length=128)

    @model_validator(mode='after')
    def validate_identity(self):
        if self.enabled and not relay.gateway_config(**self.model_dump()):
            raise ValueError('Invalid Android gateway configuration')
        return self


@router.get('/android')
def android(admin:User=Depends(only_admin), db:Session=Depends(get_db)):
    row = db.get(PlatformExtras, 1)
    if row and row.android_gateway is not None:
        return Gateway(**row.android_gateway)
    cfg = get_settings()
    return Gateway(enabled=cfg.mobile_push_gateway_enabled, gateway_url=cfg.mobile_push_gateway_url,
                   project_id=cfg.mobile_push_gateway_project, app_id=cfg.mobile_push_gateway_app_id,
                   client_api_key=cfg.mobile_push_gateway_client_api_key)


@router.put('/android')
def save_android(data:Gateway, request:Request, admin:User=Depends(only_admin), db:Session=Depends(get_db)):
    row = db.get(PlatformExtras, 1) or PlatformExtras(id=1)
    row.android_gateway = data.model_dump()
    db.add(row)
    audit(db, 'android.gateway_changed', admin, request=request, details={'enabled': data.enabled})
    db.commit()
    return data


@router.get('/android/status')
@relay.configured
def android_status(admin:User=Depends(only_admin), db:Session=Depends(get_db)):
    return {'ready': relay.ready()}
