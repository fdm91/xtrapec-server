"""Administrator-owned sidebar logo. Never accepts HTML, SVG, URLs or executable content."""
import base64
import binascii
import hashlib
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import current_user, only_admin
from app.models import BrandingSettings, User
from app.services.auditing import audit

router = APIRouter(prefix='/branding', tags=['Personalization'])
MAX_BYTES = 1024 * 1024
MAX_ENCODED = 4 * ((MAX_BYTES + 2) // 3)
MAX_WIDTH, MAX_HEIGHT = 1600, 600

class LogoIn(BaseModel):
    image_base64: str = Field(min_length=4, max_length=MAX_ENCODED)

def normalize_logo(value: str) -> bytes:
    try:
        raw = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, 'Immagine del logo non valida') from None
    if not raw or len(raw) > MAX_BYTES:
        raise HTTPException(422, 'Il logo deve avere una dimensione massima di 1 MiB')
    try:
        with Image.open(BytesIO(raw), formats=['PNG', 'JPEG', 'WEBP']) as image:
            width, height = image.size
            if not (1 <= width <= MAX_WIDTH and 1 <= height <= MAX_HEIGHT):
                raise HTTPException(422, 'Il logo deve avere dimensioni massime di 1600 × 600 pixel')
            if getattr(image, 'is_animated', False):
                raise HTTPException(422, 'Il logo non può essere animato')
            image.load()
            # Re-encode pixels only: remove metadata, trailing bytes and any input file name.
            safe = Image.new('RGBA', image.size)
            safe.paste(image.convert('RGBA'))
            output = BytesIO()
            safe.save(output, format='PNG', optimize=False)
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, SyntaxError):
        raise HTTPException(422, 'Immagine del logo non valida') from None
    data = output.getvalue()
    if len(data) > MAX_BYTES:
        raise HTTPException(422, 'Il logo deve avere una dimensione massima di 1 MiB')
    return data

@router.get('')
def read_branding(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(BrandingSettings, 1)
    return {'revision': row.revision if row else None}

@router.get('/logo')
def read_logo(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(BrandingSettings, 1)
    if not row:
        raise HTTPException(404, 'Logo personalizzato non presente')
    return Response(row.logo_png, media_type='image/png', headers={
        'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff',
        'Content-Disposition': 'inline; filename="logo.png"',
    })

@router.put('')
def save_branding(data: LogoIn, request: Request, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    logo = normalize_logo(data.image_base64)
    revision = hashlib.sha256(logo).hexdigest()
    row = db.get(BrandingSettings, 1)
    if row:
        row.logo_png, row.revision = logo, revision
    else:
        db.add(BrandingSettings(id=1, logo_png=logo, revision=revision))
    audit(db, 'branding.logo_updated', admin, request=request, details={'bytes': len(logo), 'revision': revision})
    db.commit()
    return {'revision': revision}

@router.delete('')
def reset_branding(request: Request, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    row = db.get(BrandingSettings, 1)
    if row:
        db.delete(row)
        audit(db, 'branding.logo_reset', admin, request=request)
        db.commit()
    return {'revision': None}


# Public read exposes only non-sensitive design settings, never the private logo,
# LDAP settings, user information or credentials. Writes require admin + CSRF.
from typing import Literal
from app.models import ThemeSettings

THEME_PRESETS = {
    'xtrapec': ('#286acc', '#087e78'),
    'ocean': ('#075985', '#0e7490'),
    'forest': ('#166534', '#047857'),
    'plum': ('#6b21a8', '#9333a8'),
    'slate': ('#475569', '#52647a'),
}


def _white_contrast(color: str) -> float:
    channels = [int(color[i:i+2], 16) / 255 for i in (1,3,5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 1.05 / (sum(c*w for c,w in zip(linear,(.2126,.7152,.0722)))+.05)


class ThemeIn(BaseModel):
    preset: Literal['xtrapec','ocean','forest','plum','slate','custom'] = 'xtrapec'
    login_theme: Literal['system','light','dark'] = 'system'
    primary: str = Field(default='#286acc', pattern=r'^#[0-9a-fA-F]{6}$')
    accent: str = Field(default='#087e78', pattern=r'^#[0-9a-fA-F]{6}$')
    force_theme: bool=False


@router.get('/theme')
def read_theme(response: Response, db: Session = Depends(get_db)):
    response.headers['Cache-Control'] = 'no-store'
    row = db.get(ThemeSettings, 1)
    return ({k:getattr(row,k) for k in ('preset','login_theme','primary','accent','force_theme')}
            if row else ThemeIn().model_dump())


@router.put('/theme')
def save_theme(data: ThemeIn, request: Request, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    primary, accent = THEME_PRESETS.get(data.preset, (data.primary.lower(), data.accent.lower()))
    # Light-theme foreground and white button text must remain legible;
    # the client derives a brighter, contrast-safe accent for dark surfaces.
    if min(_white_contrast(primary), _white_contrast(accent)) < 4.5:
        raise HTTPException(422, 'Scegli colori più scuri per garantire il contrasto del testo')
    values = dict(preset=data.preset, login_theme=data.login_theme, primary=primary, accent=accent,force_theme=data.force_theme)
    row = db.get(ThemeSettings, 1)
    if row:
        for k,v in values.items(): setattr(row,k,v)
    else:
        db.add(ThemeSettings(id=1, **values))
    audit(db, 'branding.theme_updated', admin, request=request, details=values)
    db.commit()
    return values


from app.dependencies import current_user
@router.get('/personal-theme')
def read_personal_theme(response:Response,user:User=Depends(current_user),db:Session=Depends(get_db)):
    global_theme=read_theme(response,db)
    if global_theme['force_theme'] or not user.personal_palette:return global_theme
    return {**global_theme,**{k:v for k,v in user.personal_palette.items() if k in ('preset','primary','accent')},'force_theme':False}

@router.put('/personal-theme')
def save_personal_theme(data:ThemeIn,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.get(ThemeSettings,1)
    if row and row.force_theme:raise HTTPException(403,'Tema imposto dall’amministratore')
    primary,accent=THEME_PRESETS.get(data.preset,(data.primary.lower(),data.accent.lower()))
    if min(_white_contrast(primary),_white_contrast(accent))<4.5:raise HTTPException(422,'Scegli colori più scuri per garantire il contrasto del testo')
    user=db.scalar(select(User).where(User.id==user.id).with_for_update().execution_options(populate_existing=True))
    palette={'preset':data.preset,'primary':primary,'accent':accent}
    user.personal_palette={**(user.personal_palette or {}),**palette}
    audit(db,'branding.personal_theme_updated',user,request=request,details={'preset':data.preset});db.commit()
    return {**palette,'login_theme':row.login_theme if row else 'system','force_theme':False}


# Card artwork is independent of the legacy color/theme contract.
class CardMotifIn(BaseModel):
    motif: Literal['aurora','bubbles','none','eclipse']='aurora'


@router.get('/card-motif')
def read_card_motif(response:Response,user:User=Depends(current_user),db:Session=Depends(get_db)):
    response.headers['Cache-Control']='private, no-store'
    row=db.get(ThemeSettings,1)
    forced=bool(row and row.force_theme)
    motif=(user.personal_palette or {}).get('motif','aurora')
    return {'motif':motif if not forced and motif in ('aurora','bubbles','none','eclipse') else 'aurora','forced':forced}


@router.put('/card-motif')
def save_card_motif(data:CardMotifIn,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.get(ThemeSettings,1)
    if row and row.force_theme:
        raise HTTPException(403,'Tema imposto dall’amministratore')
    user=db.scalar(select(User).where(User.id==user.id).with_for_update().execution_options(populate_existing=True))
    user.personal_palette={**(user.personal_palette or {}),'motif':data.motif}
    audit(db,'branding.card_motif_updated',user,request=request,details={'motif':data.motif})
    db.commit()
    return {'motif':data.motif,'forced':False}
