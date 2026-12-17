"""Contract 2. A generic signal only; never accepts PEC data or arbitrary FCM destinations."""
import asyncio
import json
import logging
import re
import sqlite3
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from gateway.config import Config
from gateway.store import Store, Fault
from gateway.provider import Provider

LOG=logging.getLogger('xtrapec.push')
OPAQUE=re.compile(r'[A-Za-z0-9_-]{43}',re.ASCII)
FCM=re.compile(r'[A-Za-z0-9_:.-]{20,4096}',re.ASCII)
APP_CHECK=re.compile(r'[A-Za-z0-9_.-]{32,8192}',re.ASCII)
HEADERS={'Cache-Control':'no-store','Pragma':'no-cache','X-Content-Type-Options':'nosniff'}
MAX_BODY=8192


def reply(data,status=200,extra=None):
    return JSONResponse(data,status_code=status,headers={**HEADERS,**(extra or {})})


def unique_object(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('duplicate key')
        out[key]=value
    return out


async def read_body(request:Request):
    raw=bytearray()
    try:
        if request.headers.get('content-type','').split(';',1)[0].strip().lower()!='application/json':
            raise Fault(415,'invalid_request')
        if request.headers.get('content-encoding','identity')!='identity':
            raise Fault(415,'invalid_request')
        async for part in request.stream():
            if len(raw)+len(part)>MAX_BODY:raise Fault(413,'request_too_large')
            raw.extend(part)
        body=json.loads(raw,object_pairs_hook=unique_object)
        if not isinstance(body,dict) or type(body.get('contract')) is not int or body['contract']!=2:
            raise ValueError()
        return body
    except (ValueError,TypeError,UnicodeError,RecursionError):
        raise Fault(422,'invalid_request') from None
    finally:
        raw[:]=b'\0'*len(raw)


def exact(body,fields):
    if set(body)!={'contract',*fields}:
        raise Fault(422,'invalid_request')


def field(body,key,pattern=OPAQUE):
    value=body.get(key)
    if not isinstance(value,str) or not pattern.fullmatch(value):
        raise Fault(422,'invalid_request')
    return value


def attestation(request,provider):
    values=request.headers.getlist('x-firebase-appcheck')
    if len(values)!=1 or not APP_CHECK.fullmatch(values[0]):
        raise Fault(401,'app_not_verified')
    provider.attest(values[0])


def bearer(request,body):
    exact(body,('binding',))
    headers=request.headers.getlist('authorization')
    if len(headers)!=1 or not headers[0].startswith('Bearer '):
        raise Fault(401,'grant_required')
    grant=headers[0][7:]
    if not OPAQUE.fullmatch(grant):
        raise Fault(401,'grant_required')
    return grant,field(body,'binding')


def create_app(config=None,store=None,provider=None):
    @asynccontextmanager
    async def lifespan(app):
        try:
            cfg=config or Config.load()
            registry=store or Store(cfg.database,cfg.key,':'.join((cfg.environment,cfg.project,cfg.app_id,cfg.package)))
            firebase=provider or Provider(cfg)
        except Exception:
            raise RuntimeError('Gateway configuration or registry unavailable') from None
        app.state.config,app.state.store,app.state.provider=cfg,registry,firebase
        firebase.start()
        async def housekeeping():
            while True:
                try:await asyncio.to_thread(registry.sweep)
                except Exception:LOG.warning('Registry housekeeping unavailable')
                await asyncio.sleep(60)
        task=asyncio.create_task(housekeeping())
        try:yield
        finally:
            task.cancel()
            try:await task
            except asyncio.CancelledError:pass
            await asyncio.to_thread(firebase.stop)

    app=FastAPI(title='XtraPEC Push Gateway',version='0.1.0',docs_url=None,redoc_url=None,
                openapi_url=None,lifespan=lifespan,redirect_slashes=False)

    @app.exception_handler(Fault)
    async def fault(request,exc):
        return reply({'contract':2,'code':exc.code},exc.status,{'Retry-After':'60'} if exc.status==429 else None)

    @app.exception_handler(sqlite3.Error)
    async def database_error(request,exc):
        LOG.warning('Registry unavailable')
        return reply({'contract':2,'code':'registry_unavailable'},503)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request,exc):
        return reply({'contract':2,'code':'invalid_request'},exc.status_code)

    @app.middleware('http')
    async def sanitized_errors(request,call_next):
        try:
            return await call_next(request)
        except Exception:
            LOG.error('Gateway request failed')
            return reply({'contract':2,'code':'unavailable'},503)

    def resources(request,operation):
        cfg,reg,fb=request.app.state.config,request.app.state.store,request.app.state.provider
        if not cfg.accept_traffic or not fb.ready():
            raise Fault(503,'provider_unavailable')
        reg.admit(operation,request.client.host if request.client else 'unknown')
        return reg,fb

    @app.get('/healthz')
    def health():
        return reply({'status':'ok'})

    @app.get('/v1/status')
    def status(request:Request, identity:bool=False):
        cfg,fb=request.app.state.config,request.app.state.provider
        result={'contract':2,'ready':bool(cfg.public_ready and cfg.accept_traffic and fb.ready())}
        if identity and result['ready']:
            result.update(project_id=cfg.project, app_id=cfg.app_id)
        return reply(result)

    @app.post('/v1/enroll/start')
    def start(request:Request,body=Depends(read_body)):
        exact(body,('token','binding'))
        token,binding=field(body,'token',FCM),field(body,'binding')
        reg,fb=resources(request,'start')
        attestation(request,fb)
        cid,nonce,expiry=reg.start(token,binding)
        try:
            result=fb.send(token,{'type':'xtrapec_enroll','binding':binding,'challenge_id':cid,'nonce':nonce},challenge=True)
            if result!='accepted':
                raise Fault(422 if result=='revoked' else 503,'challenge_unavailable')
        except Exception:
            reg.abandon(cid)
            raise
        # The nonce travels ONLY via FCM, not in this response.
        return reply({'contract':2,'challenge_id':cid,'expires_at':expiry},202)

    @app.post('/v1/enroll/confirm')
    def confirm(request:Request,body=Depends(read_body)):
        exact(body,('challenge_id','nonce','binding'))
        cid,nonce,binding=(field(body,k) for k in ('challenge_id','nonce','binding'))
        reg,fb=resources(request,'confirm')
        attestation(request,fb)
        grant,expiry=reg.confirm(cid,nonce,binding)
        return reply({'contract':2,'grant':grant,'binding':binding,'expires_at':expiry},201)

    @app.post('/v1/grants/verify')
    def verify(request:Request,body=Depends(read_body)):
        grant,binding=bearer(request,body)
        reg,_=resources(request,'verify')
        expiry=reg.verify(grant,binding)
        return reply({'contract':2,'valid':True,'expires_at':expiry})

    @app.post('/v1/deliver')
    def deliver(request:Request,body=Depends(read_body)):
        grant,binding=bearer(request,body)
        reg,fb=resources(request,'deliver')
        token=reg.claim(grant,binding)
        result=fb.send(token,{'type':'xtrapec','binding':binding})
        if result=='accepted':
            return reply({'contract':2,'accepted':True},202)
        if result=='revoked':
            reg.provider_revoked(grant,binding)
            raise Fault(410,'grant_revoked')
        raise Fault(503,'delivery_unknown')

    @app.post('/v1/grants/revoke')
    def revoke(request:Request,body=Depends(read_body)):
        grant,binding=bearer(request,body)
        # Revocation must work during provider outages and when enrollment is paused.
        reg=request.app.state.store
        reg.admit('revoke',request.client.host if request.client else 'unknown')
        reg.revoke(grant,binding)
        return reply({'contract':2,'revoked':True})

    return app


app=create_app()
