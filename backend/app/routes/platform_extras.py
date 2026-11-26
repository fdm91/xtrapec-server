from fastapi import APIRouter,Depends,Request
from pydantic import BaseModel,ConfigDict,Field,field_validator
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin
from app.models import PlatformExtras,User
from app.services.auditing import audit
from app.services.reputation import normalize_list,evaluate_sender

router=APIRouter(prefix='/platform-extras',tags=['Platform extras'])
class Settings(BaseModel):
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
    return Settings(**{k:getattr(row,k) for k in Settings.model_fields}) if row else Settings()

@router.put('')
def save(data:Settings,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=db.get(PlatformExtras,1) or PlatformExtras(id=1)
    for k,v in data.model_dump().items():setattr(row,k,v)
    db.add(row);audit(db,'platform_extras.settings_changed',admin,request=request,details={'reputation_enabled':data.reputation_enabled,'allow_count':len(data.reputation_allow),'block_count':len(data.reputation_block)});db.commit();return data


class ReputationTest(Settings):
    sender:str=Field(min_length=1,max_length=254)

@router.post('/reputation-test')
def test_reputation(data:ReputationTest,admin:User=Depends(only_admin)):
    # Tests draft values without saving, changing a message or contacting a provider.
    if not data.reputation_enabled:return {'decision':'disabled','match':None}
    return evaluate_sender(data.sender,data.reputation_allow,data.reputation_block)
