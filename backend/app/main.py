import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from sqlalchemy import func, select, text
from app.config import get_settings
from app.http_security import PrivateAPIHeaders
from app.database import SessionLocal, verify_external_connection
from app.models import User,InstallationMode
from app.security import fernet, hash_password
from app.routes import audit, auth, mailboxes, messages, users, contacts, drafts, workflow, integrations, notifications, security_factors, access_groups, ldap_directory, imap_folders, system_mail, bulk_campaigns, strong_auth_policies, imap_archive, branding, mailbox_roles, browser_push, operations

log = logging.getLogger('xtrapec.api')


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    fernet()  # Fail closed on missing or malformed key.
    with SessionLocal() as db:
        verify_external_connection(db.connection(), settings)
        from app.services.storage import require_archive_ready
        require_archive_ready(db)
        if not db.get(InstallationMode,1):raise RuntimeError('Installation mode migration missing')
        count = db.scalar(select(func.count()).select_from(User))
        if count == 0:
            if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
                raise RuntimeError('Impostare BOOTSTRAP_ADMIN_EMAIL e BOOTSTRAP_ADMIN_PASSWORD al primo avvio')
            username = settings.bootstrap_admin_email.strip().lower()
            from app.services.password_policy import validate_password
            validate_password(db,settings.bootstrap_admin_password)
            admin = User(username=username, email=username, role='admin',
                         first_name='Admin', is_owner=True, password_hash=hash_password(settings.bootstrap_admin_password))
            db.add(admin)
            db.commit()
            log.info('First administrator initialized')
    from threading import Event, Thread
    from app.services.release_info import automatic_loop
    stop = Event()
    thread = None
    if settings.update_auto_check and settings.update_image_namespace:
        thread = Thread(target=automatic_loop, args=(stop,), daemon=True, name='xtrapec-release-check')
        thread.start()
    try:
        yield
    finally:
        stop.set()
        if thread is not None:thread.join(timeout=1)


app = FastAPI(title='XtraPEC API', version=get_settings().app_version,
              description='XtraPEC REST API',
              docs_url='/api/docs', redoc_url=None, openapi_url='/api/openapi.json', lifespan=lifespan)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    errors=exc.errors()
    # Never echo submitted values, secret inputs or pydantic exception context.
    if any(e.get('loc',())[-1:] in (('email',),('email_address',)) for e in errors):
        message='Indirizzo email non valido: inserire un indirizzo con dominio valido (non riservato ai test)'
    elif any(e.get('loc',())[-1:] in (('password',),('new_password',)) for e in errors):
        message='La password non rispetta la policy di complessità'
    else:
        message='Dati non validi: verificare i campi obbligatori e i formati richiesti'
    return JSONResponse(status_code=422,content={'detail':message})

app.include_router(auth.router, prefix='/api/v1')
from app.routes import recovery
app.include_router(recovery.router, prefix='/api/v1')
from app.routes import installation
app.include_router(installation.router,prefix='/api/v1')
from app.routes import impersonation
app.include_router(impersonation.router, prefix='/api/v1')
from app.routes import admin_actions
app.include_router(admin_actions.router, prefix='/api/v1')
app.include_router(users.router, prefix='/api/v1')
app.include_router(mailboxes.router, prefix='/api/v1')
from app.routes import provider_retention
app.include_router(provider_retention.router, prefix='/api/v1')
app.include_router(messages.router, prefix='/api/v1')
app.include_router(audit.router, prefix='/api/v1')
app.include_router(contacts.router, prefix='/api/v1')
app.include_router(drafts.router, prefix='/api/v1')
app.include_router(workflow.router, prefix='/api/v1')
app.include_router(integrations.router, prefix='/api/v1')
app.include_router(integrations.external, prefix='/api/v1')
app.include_router(notifications.router, prefix='/api/v1')
app.include_router(security_factors.router, prefix='/api/v1')
app.include_router(access_groups.router, prefix='/api/v1')
app.include_router(ldap_directory.router, prefix='/api/v1')
app.include_router(imap_folders.router, prefix='/api/v1')
app.include_router(imap_archive.router, prefix='/api/v1')
app.include_router(system_mail.router, prefix='/api/v1')
app.include_router(bulk_campaigns.router, prefix='/api/v1')
app.include_router(strong_auth_policies.router, prefix='/api/v1')
app.include_router(branding.router, prefix='/api/v1')
app.include_router(mailbox_roles.router, prefix='/api/v1')
app.include_router(browser_push.router,prefix='/api/v1')
from app.routes import mobile_push
app.include_router(mobile_push.router,prefix='/api/v1')
app.include_router(mobile_push.public)
app.include_router(operations.router,prefix='/api/v1')
from app.routes import client_ip, platform_extras, log_policy, backups, release_info,composition,retirement
app.include_router(composition.router,prefix='/api/v1')
app.include_router(retirement.router,prefix='/api/v1')
app.include_router(client_ip.router,prefix='/api/v1')
app.include_router(platform_extras.router,prefix='/api/v1')
app.include_router(log_policy.router,prefix='/api/v1')
app.include_router(backups.router,prefix='/api/v1')
app.include_router(release_info.router,prefix='/api/v1')


@app.get('/api/health')
def health():
    with SessionLocal() as db:
        db.execute(text('SELECT 1'))
    return {'status': 'ok', 'version': get_settings().app_version}


# Outside FastAPI error middleware so even unhandled API 500 responses are no-store.
application = PrivateAPIHeaders(app)
