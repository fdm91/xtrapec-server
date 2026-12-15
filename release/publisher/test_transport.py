"""Synthetic API contracts; no HTTP calls, real tokens or registry writes."""
import base64
import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from types import MappingProxyType
from dataclasses import replace
from unittest.mock import patch
import executor as e
import transport as t


def raw(obj):
    return json.dumps(obj).encode()


def sample():
    images={f'fdm91/xtrapec-{x}:1.0.0':'sha256:'+hashlib.sha256(x.encode()).hexdigest()
            for x in ('api','web','postgres')}
    return e.Plan('a'*64,'b'*40,'c'*40,'d'*40,'e'*40,'f'*64,
                  dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=1),MappingProxyType(images),
                  MappingProxyType({e.NOTES:hashlib.sha256(b'notes\n').hexdigest()}),
                  'ghcr.io/fdm91/synthetic-staging')


class GitTests(unittest.TestCase):
    def setUp(self):
        self.p=sample();self.calls=[];self.refs=[];self.release_rows=[];self.assets=[];self.latest=None
        self.g=t.GitHub('synthetic-token',send=self.send);self.obj='d'*40

    def send(self,host,path,**kw):
        self.calls.append((host,path,kw))
        if host==t.UPLOADS:
            self.assertEqual(kw['method'],'POST');self.assertEqual(kw['headers']['Content-Length'],'6')
            self.assertEqual(kw['body'].read(),b'notes\n')
            return 201,{},raw({'name':e.NOTES,'size':6,'state':'uploaded','digest':'sha256:'+self.p.assets[e.NOTES]})
        if host=='github.com':
            self.assertNotIn('Authorization',kw['headers'])
            return 302,{'location':'https://release-assets.githubusercontent.com/synthetic'},(0,t.sha(b''))
        if host=='release-assets.githubusercontent.com':
            self.assertNotIn('Authorization',kw['headers'])
            return 200,{},(6,t.sha(b'notes\n'))
        self.assertEqual(host,t.API);s=path.removeprefix(t.REPO)
        method=kw.get('method','GET');data=json.loads(kw['body']) if kw.get('body') else None
        if s=='/git/matching-refs/tags/':return 200,{},raw(self.refs)
        if s=='/git/tags' and method=='POST':
            return 201,{},raw({'sha':self.obj,'tag':data['tag'],'message':data['message'],'object':{'sha':data['object'],'type':'commit'}})
        if s=='/git/tags/'+self.obj:
            return 200,{},raw({'sha':self.obj,'tag':e.TAG,'message':self.g.tag_message(self.p),'object':{'sha':self.p.source,'type':'commit'}})
        if s=='/git/refs' and method=='POST':
            self.refs.append({'ref':data['ref'],'object':{'sha':data['sha'],'type':'tag' if data['sha']==self.obj else 'commit'}})
            return 201,{},raw(self.refs[-1])
        if s=='/releases?per_page=100':return 200,{},raw(self.release_rows)
        if s=='/releases/latest':return (404,{},raw({'message':'Not Found'})) if self.latest is None else (200,{},raw(self.latest))
        if s=='/releases/8/assets?per_page=100':return 200,{},raw(self.assets)
        if s=='/releases' and method=='POST':
            self.assertEqual(data['target_commitish'],self.p.source);self.assertEqual(data['make_latest'],'false')
            self.release_rows=[{'id':8,'tag_name':e.TAG,'name':e.TAG,'draft':True,'prerelease':False,'body':data['body']}]
            return 201,{},raw(self.release_rows[0])
        if s=='/releases/8' and method=='PATCH':
            self.assertEqual(data,{'draft':False,'prerelease':False,'make_latest':'true'})
            self.release_rows[0]['draft']=False;self.latest=self.release_rows[0].copy()
            return 200,{},raw(self.latest)
        raise AssertionError('unhandled fixture')

    def test_exact_tag_and_alias_creation_only(self):
        self.g.create_tag(self.p,e.TAG,self.p.source,annotated=True)
        self.g.create_tag(self.p,'stable',self.p.source,annotated=False)
        self.assertEqual(self.g.tags(self.p),{e.TAG:self.p.source,'stable':self.p.source})
        self.assertEqual([x[1] for x in self.calls if x[2].get('method')=='POST'],
                         [t.REPO+'/git/tags',t.REPO+'/git/refs',t.REPO+'/git/refs'])

    def test_existing_tag_rejected(self):
        self.g.create_tag(self.p,e.TAG,self.p.source,annotated=True)
        with self.assertRaises(e.ExecutionBlocked):self.g.create_tag(self.p,e.TAG,self.p.source,annotated=True)
        self.assertEqual(sum(x[2].get('method')=='POST' for x in self.calls),2)

    def test_wrong_commit_and_channel_rejected(self):
        for name,commit,annotated in [(e.TAG,'f'*40,True),('develop',self.p.source,False),('latest',self.p.source,True)]:
            with self.assertRaises(e.ExecutionBlocked):self.g.create_tag(self.p,name,commit,annotated=annotated)
        self.assertFalse(self.calls)

    def test_retained_tag_pins_original_object_and_approval(self):
        self.p=replace(self.p, retained_tag=(self.obj,'f'*64))
        self.refs=[{'ref':'refs/tags/'+e.TAG,'object':{'type':'tag','sha':self.obj}}]
        self.assertEqual(self.g.tag_message(self.p),'xtraPEC 1.0.0\nApproved manifest SHA256: '+'f'*64)
        self.assertEqual(self.g.tags(self.p),{e.TAG:self.p.source})
        self.assertEqual(self.g.tags(self.p,anonymous=True),{e.TAG:self.p.source})
        self.p=replace(self.p,retained_tag=('0'*40,'f'*64))
        with self.assertRaises(e.ExecutionBlocked):
            self.g.tags(self.p)

    def test_retained_tag_never_recreated_even_if_missing(self):
        self.p=replace(self.p,retained_tag=(self.obj,'f'*64))
        with self.assertRaises(e.ExecutionBlocked):
            self.g.create_tag(self.p,e.TAG,self.p.source,annotated=True)
        self.assertEqual(self.calls,[])

    def test_retained_tag_rejects_changed_approval_annotation(self):
        self.p=replace(self.p,retained_tag=(self.obj,'f'*64))
        self.refs=[{'ref':'refs/tags/'+e.TAG,'object':{'type':'tag','sha':self.obj}}]
        original=self.g._send
        def send(host,path,**kw):
            status,h,body=original(host,path,**kw)
            if path==t.REPO+'/git/tags/'+self.obj:
                row=json.loads(body);row['message']='xtraPEC 1.0.0\nApproved manifest SHA256: '+self.p.approval_sha256
                body=raw(row)
            return status,h,body
        self.g._send=send
        with self.assertRaises(e.ExecutionBlocked):
            self.g.tags(self.p)

    def test_unexpected_tag_rejected(self):
        self.refs=[{'ref':'refs/tags/other','object':{'type':'commit','sha':self.p.source}}]
        with self.assertRaises(e.ExecutionBlocked):self.g.tags(self.p)

    def test_empty_and_draft_and_latest(self):
        self.assertEqual(self.g.release(self.p),(None,None))
        self.assertEqual(self.g.create_draft(self.p,e.TAG,e.TAG,b'notes\n'),8)
        r,l=self.g.release(self.p);self.assertTrue(r.draft);self.assertIsNone(l)
        self.g.publish(8);r,l=self.g.release(self.p);self.assertFalse(r.draft);self.assertEqual(l,e.TAG)

    def test_latest_conflict(self):
        self.latest={'id':1,'tag_name':'v9.0.0'}
        with self.assertRaises(e.ExecutionBlocked):self.g.release(self.p)

    def test_asset_upload_and_public_byte_readback(self):
        self.g.create_draft(self.p,e.TAG,e.TAG,b'notes\n')
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/e.NOTES;f.write_bytes(b'notes\n')
            self.g.upload_asset(self.p,8,e.NOTES,f,self.p.assets[e.NOTES])
        self.assets=[{'id':9,'name':e.NOTES,'digest':'sha256:'+self.p.assets[e.NOTES],'size':6,'state':'uploaded','updated_at':'synthetic'}]
        self.g.publish(8)
        self.g.release(self.p,anonymous=True,download=True);self.g.release(self.p,anonymous=True,download=True)
        self.assertEqual(sum(c[0]=='release-assets.githubusercontent.com' for c in self.calls),1)
        for host,path,kw in self.calls:
            if host in t.ASSET_HOSTS:self.assertNotIn('Authorization',kw['headers'])

    def test_asset_digest_metadata_mismatch(self):
        self.g.create_draft(self.p,e.TAG,e.TAG,b'notes\n')
        self.assets=[{'id':9,'name':e.NOTES,'digest':'sha256:'+'0'*64,'size':6,'state':'uploaded'}]
        with self.assertRaises(e.ExecutionBlocked):self.g.release(self.p)

    def test_download_redirect_to_other_host_denied(self):
        self.g._send=lambda *a,**k:(302,{'location':'https://example.invalid/synthetic'},(0,''))
        with self.assertRaises(e.ExecutionBlocked):self.g.download_asset(e.NOTES,6,t.sha(b'notes\n'))

    def test_pagination_not_absence(self):
        self.g._send=lambda *a,**k:(200,{'link':'next'},b'[]')
        with self.assertRaises(e.ExecutionBlocked):self.g.tags(self.p)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=sample()
        self.src=Path(self.tmp.name)/'src';self.dst=Path(self.tmp.name)/'dst'
        self.src.write_text('{}');self.src.chmod(0o600)
        self.dst.write_text(json.dumps({'auths':{'docker.io':{'auth':base64.b64encode(b'fdm91:synthetic').decode()}}}));self.dst.chmod(0o600)
        self.r=t.Registry(self.src,self.dst,send=self.send);self.calls=[];self.tags=[];self.bad=False;self.page=False
        self.registry_code=200;self.errors=[{'code':'NAME_UNKNOWN'}];self.hub_code=200
        self.meta_patch={};self.hub_tags={'count':0,'next':None,'previous':None,'results':[]};self.hub_page=False
        self.man=raw({'schemaVersion':2,'mediaType':'application/vnd.oci.image.manifest.v1+json'})

    def send(self,host,path,**kw):
        self.calls.append((host,path,kw))
        if host==t.AUTH:return 200,{},raw({'token':'synthetic-bearer'})
        if host==t.HUB_CONTROL:
            if path=='/v2/auth/token':
                self.assertEqual(kw['method'],'POST')
                self.assertEqual(json.loads(kw['body']),{'identifier':'fdm91','secret':'synthetic'})
                return self.hub_code,{},raw({'access_token':'synthetic-hub'})
            self.assertEqual(kw['headers']['Authorization'],'Bearer synthetic-hub')
            if '/tags?' in path:
                return 200,{'link':'next'} if self.hub_page else {},raw(self.hub_tags)
            return 200,{},raw({'name':path.rsplit('/',1)[1],'namespace':'fdm91','is_private':False,**self.meta_patch})
        if '/tags/list?' in path:
            repo=path.split('/v2/')[1].split('/tags/')[0]
            return self.registry_code,{'link':'next'} if self.page else {},raw({'name':repo,'tags':self.tags} if self.registry_code==200 else {'errors':self.errors})
        return 200,{'docker-content-digest':'sha256:'+'0'*64 if self.bad else t.sha(self.man)},self.man

    def test_authenticated_empty_inventory(self):
        self.assertEqual(self.r.observe(self.p),{})
        self.assertEqual(len([c for c in self.calls if '/tags/list?' in c[1]]),3)
        self.assertTrue(all(c[2]['headers']['Authorization'].startswith('Basic ') for c in self.calls if c[0]==t.AUTH))

    def test_first_push_name_unknown_requires_positive_empty_hub(self):
        self.registry_code=404
        self.assertEqual(self.r.observe(self.p),{})
        self.assertEqual(sum(c[0]==t.HUB_CONTROL and c[1]=='/v2/auth/token' for c in self.calls),3)
        self.assertEqual(sum(c[0]==t.HUB_CONTROL and '/tags?' in c[1] for c in self.calls),3)

    def test_other_registry_errors_never_fallback(self):
        for code, errors in [(401,[{'code':'UNAUTHORIZED'}]),(403,[{'code':'DENIED'}]),
                             (404,[{'code':'DENIED'}]),(404,[]),(404,[{'code':'NAME_UNKNOWN'},{'code':'DENIED'}])]:
            with self.subTest(code=code,errors=errors):
                self.registry_code=code;self.errors=errors;self.calls.clear()
                with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)
                self.assertFalse(any(c[0]==t.HUB_CONTROL for c in self.calls))

    def test_name_unknown_with_paginated_registry_denied(self):
        self.registry_code=404;self.page=True
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)
        self.assertFalse(any(c[0]==t.HUB_CONTROL for c in self.calls))

    def test_hub_auth_failure_denied(self):
        self.registry_code=404;self.hub_code=401
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)

    def test_hub_wrong_owner_private_or_name_denied(self):
        self.registry_code=404
        for row in ({'namespace':'other'},{'is_private':True},{'name':'other'},{'user':'other'}):
            with self.subTest(row=row):
                self.meta_patch=row
                with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)

    def test_hub_nonempty_incomplete_or_paginated_denied(self):
        self.registry_code=404
        original=self.hub_tags.copy()
        for row in ({'count':1},{'results':[{'name':'1.0.0'}]},{'next':'next'},{'previous':'previous'},{'count':False}):
            with self.subTest(row=row):
                self.hub_tags={**original,**row}
                with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)
        self.hub_tags=original;self.hub_page=True
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)

    def test_registry_disappearance_after_tag_seen_denied(self):
        self.tags=['1.0.0'];self.assertEqual(len(self.r.observe(self.p)),3)
        self.tags=[]
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)
        self.registry_code=404;self.calls.clear()
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)
        self.assertFalse(any(c[0]==t.HUB_CONTROL for c in self.calls))

    def test_unexpected_tags_and_pagination_rejected(self):
        self.tags=['unknown']
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)
        self.tags=[];self.page=True
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)

    def test_public_readback_anonymous_and_digest(self):
        out=self.r.public_images(self.p,self.p.images)
        self.assertEqual(out,{r:t.sha(self.man) for r in self.p.images})
        self.assertTrue(all('Authorization' not in c[2]['headers'] for c in self.calls if c[0]==t.AUTH))
        self.r.public_images(self.p,self.p.images)
        self.assertEqual(sum(c[0]==t.HUB and '/manifests/' in c[1] and c[2].get('method')!='HEAD' for c in self.calls),3)
        self.bad=True
        with self.assertRaises(e.ExecutionBlocked):self.r.public_images(self.p,self.p.images)

    def test_wrong_authfile_mode_rejected(self):
        self.dst.chmod(0o644)
        with self.assertRaises(e.ExecutionBlocked):self.r.observe(self.p)
        self.assertFalse(self.calls)

    def test_source_digest_drift(self):
        with patch.object(t.subprocess,'run',return_value=t.subprocess.CompletedProcess([],0,b'wrong')):
            with self.assertRaises(e.ExecutionBlocked):self.r.verify_sources(self.p)

    def test_correct_authfile_selected_for_alias(self):
        ref,digest=next(iter(self.p.aliases.items()));repo=ref.rsplit(':',1)[0]
        with patch.object(e,'copy_preserving_digest') as copy:
            self.r.copy_image(self.p,'docker.io/'+repo+'@'+digest,'docker.io/'+ref,digest)
            copy.assert_called_once_with(self.p,'docker.io/'+repo+'@'+digest,'docker.io/'+ref,digest,self.dst,self.dst)

    def test_guard_does_not_accept_boolean(self):
        b=t.PublicationBackend(None,self.r,guard=lambda *a:True,smoke=lambda p:None)
        with self.assertRaises(e.ExecutionBlocked):b.authorize(self.p,'preflight')
        self.assertIsNone(b.plan)


if __name__=='__main__':unittest.main()
