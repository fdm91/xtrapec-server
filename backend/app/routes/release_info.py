"""Session-authenticated version and public registry metadata."""
from fastapi import APIRouter, Depends
from app.dependencies import current_user
from app.models import User
from app.services.release_info import information

router=APIRouter(prefix='/release',tags=['Version'])

@router.get('')
def release_information(user:User=Depends(current_user)):
    return information()

@router.post('/check')
def check_updates(user:User=Depends(current_user)):
    return information(refresh=True)
