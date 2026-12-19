"""Admin UI/API for independent SMTP alerts, never a PEC sending relay."""
from uuid import UUID
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, model_validator, TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin
from app.models import SystemMailSettings, User, EmailOutbox
from app.security import encrypt_secret
from app.services.auditing import audit
from app.services.system_mail import config_safe, send_email, current_config, policy_lock, suppress_pending

router = APIRouter(prefix='/system-mail', tags=['System Mail'])


class MailSettingsIn(BaseModel):
    enabled: bool = False
    provider: Literal['smtp','exchange','graph','exo_oauth'] = 'smtp'
    graph_tenant: str = Field(default='',max_length=36)
    graph_client: str = Field(default='',max_length=36)
    graph_secret: str | None = Field(default=None,max_length=500)
    host: str = Field(default='', max_length=253)
    port: int = Field(default=465, ge=1, le=65535)
    security: str = Field(default='ssl', pattern='^(ssl|starttls)$')
    username: str = Field(default='', max_length=254)
    password: str | None = Field(default=None, max_length=500)
    from_address: str = Field(default='', max_length=254)
    send_new_mail: bool = False
    send_sync_errors: bool = False
    send_quota_alerts: bool = False
    quota_threshold_percent: int = Field(default=90, ge=50, le=99)

    @model_validator(mode='after')
    def smtp_identity(self):
        if self.enabled:
            if self.provider not in ('graph','exo_oauth') and (not self.host or self.host != self.host.strip() or any(c in self.host for c in '\r\n\x00')):
                raise ValueError('Host SMTP obbligatorio e valido')
            if self.provider in ('graph','exo_oauth'):
                try: UUID(self.graph_tenant);UUID(self.graph_client)
                except ValueError: raise ValueError('Tenant ID e Client ID Graph non validi') from None
            try:
                TypeAdapter(EmailStr).validate_python(self.from_address)
            except ValueError:
                raise ValueError('Mittente SMTP non valido') from None
        if any(c in self.from_address for c in '\r\n\x00'):
            raise ValueError('Mittente SMTP non valido')
        if self.provider not in ('graph','exo_oauth') and self.username and self.password == '':
            raise ValueError('Password SMTP vuota')
        return self


@router.get('/settings')
def get_settings(admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    return config_safe(db.get(SystemMailSettings, 1))


@router.put('/settings')
def put_settings(data: MailSettingsIn, request: Request,
                 admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    policy_lock(db, exclusive=True)
    config = current_config(db)
    # Clear historical backlog before the first enable, or on every disable.
    if not data.enabled or not config or not config.enabled:
        suppress_pending(db)
    if not config:
        config = SystemMailSettings(id=1)
        db.add(config)
    values = data.model_dump(exclude={'password','graph_secret'})
    for k, v in values.items():
        setattr(config, k, str(v) if k == 'from_address' else v)
    if data.password is not None:
        if not data.password:
            raise HTTPException(422, 'Password SMTP vuota')
        config.password_encrypted = encrypt_secret(data.password)
    if data.graph_secret is not None:
        if not data.graph_secret: raise HTTPException(422,'Client secret Graph mancante')
        config.graph_secret_encrypted=encrypt_secret(data.graph_secret)
    if config.enabled and config.provider in ('graph','exo_oauth') and not config.graph_secret_encrypted:
        raise HTTPException(422,'Client secret Graph mancante')
    if config.enabled and config.provider not in ('graph','exo_oauth') and config.username and not config.password_encrypted:
        raise HTTPException(422, 'Password SMTP mancante')
    audit(db, 'system_mail.settings_changed', admin, request=request,
          details={'changed_fields': sorted(values)})
    db.commit()
    return config_safe(config)


@router.post('/test')
def test_mail(request: Request, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    policy_lock(db)
    config = current_config(db)
    if not config or not config.enabled:
        raise HTTPException(409, 'Attivare il servizio notifiche email prima del test')
    try:
        send_email(config, admin.email, 'XtraPEC: verifica notifiche email',
                   'Invio di prova del servizio notifiche XtraPEC.')
    except Exception as exc:
        audit(db, 'system_mail.test_failed', admin, request=request,
              details={'error_type': type(exc).__name__})
        db.commit()
        raise HTTPException(502, 'Invio email non confermato: verificare il servizio') from None
    audit(db, 'system_mail.test_sent', admin, request=request)
    db.commit()
    return {'ok': True}


@router.get('/outbox')
def outbox(admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(EmailOutbox).order_by(EmailOutbox.created_at.desc()).limit(100))
    return [{k: getattr(x, k) for k in ('id', 'kind', 'status', 'to_address',
                                        'created_at', 'attempted_at', 'error_type')} for x in rows]
