"""Branding validation, authorization, metadata stripping and isolated persistence."""
import base64
from io import BytesIO
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.dependencies import current_user
from app.models import User, AuditEvent, BrandingSettings
from app.routes.branding import router, normalize_logo


def image_data(size=(80, 30), fmt='PNG'):
    out=BytesIO()
    Image.new('RGB', size, '#926028').save(out, format=fmt)
    return base64.b64encode(out.getvalue()).decode()

@pytest.fixture
def env():
    engine=create_engine('sqlite+pysqlite://', connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine, expire_on_commit=False)()
    admin=User(username='brandadmin',email='brand@example.org',role='admin',password_hash='x')
    reader=User(username='brandreader',email='reader@example.org',role='operator',password_hash='x')
    db.add_all([admin,reader]);db.commit()
    app=FastAPI();app.include_router(router,prefix='/api/v1')
    active=[admin]
    app.dependency_overrides[get_db]=lambda:db
    app.dependency_overrides[current_user]=lambda:active[0]
    try:
        with TestClient(app) as client: yield client,db,active,reader
    finally:db.close();engine.dispose()


def test_default_save_read_replace_reset(env):
    c,db,active,reader=env
    p='/api/v1/branding'
    assert c.get(p).json()=={'revision':None}
    assert c.get(p+'/card-motif').json()=={'motif':'aurora','forced':False}
    assert c.put(p+'/card-motif',json={'motif':'invalid'}).status_code==422
    assert c.put(p+'/card-motif',json={'motif':'bubbles'}).json()=={'motif':'bubbles','forced':False}
    assert c.put(p+'/personal-theme',json={'preset':'ocean'}).status_code==200
    assert c.get(p+'/card-motif').json()['motif']=='bubbles'
    assert 'motif' not in c.get(p+'/personal-theme').json()
    active[0]=reader
    assert c.get(p+'/card-motif').json()['motif']=='aurora'
    assert c.put(p+'/card-motif',json={'motif':'none'}).status_code==200
    active[0]=db.scalar(select(User).where(User.role=='admin'))
    assert c.put(p+'/theme',json={'force_theme':True}).status_code==200
    active[0]=reader
    assert c.get(p+'/card-motif').json()=={'motif':'aurora','forced':True}
    assert c.put(p+'/card-motif',json={'motif':'eclipse'}).status_code==403
    active[0]=db.scalar(select(User).where(User.role=='admin'))
    assert c.put(p+'/theme',json={'force_theme':False}).status_code==200
    active[0]=reader
    assert c.get(p+'/card-motif').json()['motif']=='none'
    active[0]=db.scalar(select(User).where(User.role=='admin'))
    assert c.get(p+'/logo').status_code==404
    a=c.put(p,json={'image_base64':image_data(fmt='JPEG')})
    assert a.status_code==200,a.text
    first=a.json()['revision'];assert len(first)==64
    active[0]=reader
    assert c.get(p).json()['revision']==first
    logo=c.get(p+'/logo');assert logo.headers['content-type']=='image/png'
    assert logo.headers['x-content-type-options']=='nosniff'
    assert logo.headers['cache-control']=='private, no-store'
    assert Image.open(BytesIO(logo.content)).size==(80,30)
    assert c.put(p,json={'image_base64':image_data()}).status_code==403
    assert c.delete(p).status_code==403
    admin=db.scalar(select(User).where(User.role=='admin'));active[0]=admin
    b=c.put(p,json={'image_base64':image_data((120,40))});assert b.status_code==200
    assert b.json()['revision']!=first
    assert len(list(db.scalars(select(BrandingSettings))))==1
    assert c.delete(p).json()=={'revision':None}
    assert c.get(p+'/logo').status_code==404
    assert [x.action for x in db.scalars(select(AuditEvent))].count('branding.logo_updated')==2
    assert db.scalar(select(AuditEvent).where(AuditEvent.action=='branding.logo_reset')) is not None

@pytest.mark.parametrize('data',['xxxx','!!!=',base64.b64encode(b'<svg onload="alert(1)"/>').decode(),image_data((1601,10)),image_data((10,601))])
def test_invalid_or_excessive_dimensions_rejected(env,data):
    c,db,_,_=env
    assert c.put('/api/v1/branding',json={'image_base64':data}).status_code==422
    assert db.get(BrandingSettings,1) is None


def test_reencoding_removes_metadata_and_trailing_bytes():
    from PIL.PngImagePlugin import PngInfo
    out=BytesIO();meta=PngInfo();meta.add_text('secret','untrusted metadata')
    Image.new('RGB',(20,20),'white').save(out,format='PNG',pnginfo=meta)
    safe=normalize_logo(base64.b64encode(out.getvalue()+b'UNTRUSTED_TRAILING_BYTES').decode())
    assert b'UNTRUSTED_TRAILING_BYTES' not in safe
    assert 'secret' not in Image.open(BytesIO(safe)).info
