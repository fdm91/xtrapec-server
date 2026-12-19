import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import local as p
import smoke
from remote_portainer import expected_remote
from test_remote_portainer import SOURCE

D = 'sha256:' + 'a'*64
C = 'b'*40


def fixture(root):
    assets = root/'assets'; assets.mkdir()
    v = '1.1.0'; names = ['RELEASE_NOTES.md', *(f'xtrapec-{v}-{x}.zip' for x in ('installation','notices','sbom'))]
    for name in names: (assets/name).write_text('synthetic '+name)
    with zipfile.ZipFile(assets/f'xtrapec-{v}-installation.zip','w') as z:
        members={f'portainer.{k}.{phase}.yaml':SOURCE.encode() for k in ('integrated','external') for phase in ('preflight','sync')}
        members.update(expected_remote(members))
        for name,content in members.items():z.writestr(name,content)
    (assets/'SHA256SUMS.txt').write_text(''.join(f'{p.sha(assets/n)}  {n}\n' for n in names))
    ev = root/'evidence.json'; ev.write_text('{}')
    return {'version':v, 'commit':C, 'ci_run':123, 'schema':'039_test',
            'security_valid_until':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=1)).isoformat(),
            'images': {n:{'source':f'ghcr.io/fdm91/stage-{n}@{D}','digest':D,'platform_digest':D} for n in ('api','web')},
            'database':{'ref':'docker.io/library/postgres@'+D,'digest':D,'platform_digest':D},
            'assets':{f.name:p.sha(f) for f in assets.iterdir()},
            'evidence':{g:{'status':'PASS','file':ev.name,'sha256':p.sha(ev)} for g in p.GATES}}


class LocalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name); self.m=fixture(self.root)

    def test_exact_inputs(self):
        self.assertIs(p.verify_inputs(self.root,self.m),self.m)
        p.check_fresh(self.m)

    def test_optional_upgrade_manifest_must_match_publish_target(self):
        target = self.m['version']
        self.m['images']['api']['platform_digest'] = 'sha256:' + 'b'*64
        metadata = {'format': 1, 'target': target, 'namespace': 'fdm91', 'tested_edges': [{
            'from': '1.0.0', 'to': target, 'source_schema': '038_provider_retention',
            'source_postgres_major': 17, 'architectures': ['amd64'],
        }], 'releases': {target: {
            'schema': self.m['schema'], 'postgres_major': 17,
            'images': {'amd64': {'api': self.m['images']['api']['platform_digest'], 'web': D, 'postgres': D}},
        }}}
        folder = self.root / 'assets'
        path = folder / 'upgrade-manifest.json'
        sums = folder / 'SHA256SUMS.txt'

        def update_asset():
            path.write_text(json.dumps(metadata))
            self.m['assets'][path.name] = p.sha(path)
            sums.write_text(''.join(f'{digest}  {name}\n' for name, digest in sorted(self.m['assets'].items())
                                    if name != sums.name))
            self.m['assets'][sums.name] = p.sha(sums)

        update_asset()
        p.verify_inputs(self.root, self.m)
        with patch.dict(metadata['releases'][target]['images']['amd64'], postgres='sha256:' + 'c'*64):
            update_asset()
            with self.assertRaisesRegex(ValueError, 'upgrade target differs'):
                p.verify_inputs(self.root, self.m)
        with patch.dict(metadata, tested_edges=[{**metadata['tested_edges'][0], 'to': '1.0.0'}]):
            update_asset()
            with self.assertRaisesRegex(ValueError, 'invalid edge'):
                p.verify_inputs(self.root, self.m)

    def test_invalid_version_and_order(self):
        for v in ('1.01.0','1.0.0-rc.0','../1.0.0','v1.0.0'):
            with self.assertRaises(ValueError): p.version_key(v)
        self.assertLess(p.version_key('1.1.0-rc.10'),p.version_key('1.1.0'))
        self.assertLess(p.version_key('1.1.0-beta.9'),p.version_key('1.1.0-rc.1'))

    def test_changed_asset_blocks(self):
        (self.root/'assets/RELEASE_NOTES.md').write_text('changed')
        with self.assertRaises(ValueError): p.verify_inputs(self.root,self.m)

    def test_unlisted_asset_blocks(self):
        (self.root/'assets/private.json').write_text('not a public asset')
        with self.assertRaises(ValueError): p.verify_inputs(self.root,self.m)

    def test_wrong_checksum_inventory_blocks(self):
        q=self.root/'assets/SHA256SUMS.txt'; q.write_text(''); self.m['assets'][q.name]=p.sha(q)
        with self.assertRaises(ValueError): p.verify_inputs(self.root,self.m)

    def test_missing_evidence_and_expired_security(self):
        self.m['security_valid_until']='2000-01-01T00:00:00Z'
        with self.assertRaises(ValueError): p.check_fresh(self.m)
        self.m['evidence'].pop('dr')
        with self.assertRaises(ValueError): p.verify_inputs(self.root,self.m)

    def test_changed_evidence_blocks(self):
        (self.root/'evidence.json').write_text('changed')
        with self.assertRaises(ValueError): p.verify_inputs(self.root,self.m)

    def test_official_db_and_custom_db(self):
        self.assertEqual(smoke.refs(self.m)['db'][0],self.m['database']['ref'])
        self.m['images']['postgres']=self.m['images']['api'].copy(); self.m.pop('database')
        p.verify_inputs(self.root,self.m)
        self.assertTrue(smoke.refs(self.m)['db'][0].startswith('docker.io/fdm91/xtrapec-postgres@'))

    def test_invalid_source_registry(self):
        self.m['images']['api']['source']='docker.io/other/image@'+D
        with self.assertRaises(ValueError): p.verify_inputs(self.root,self.m)

    def test_alias_collision_and_retry(self):
        p.allowed(None,'old','new'); p.allowed('old','old','new'); p.allowed('new','old','new')
        with self.assertRaises(ValueError): p.allowed('other','old','new')
        with patch.object(p.time,'sleep'):
            p.wait_for(iter([False,False,True]).__next__,True,'not visible')
            with self.assertRaises(ValueError): p.wait_for(lambda:False,True,'not visible',2)

    def test_previous_version_no_downgrade(self):
        with patch.object(p,'releases',return_value=[{'tag_name':'v1.0.0','draft':False}]):
            self.assertEqual(p.previous_version(self.m),'1.0.0')
        with patch.object(p,'releases',return_value=[{'tag_name':'v1.2.0','draft':False}]):
            with self.assertRaises(ValueError): p.previous_version(self.m)

    def test_prerelease_preserves_stable(self):
        self.m['version']='1.1.0-rc.2'
        with patch.object(p,'releases',return_value=[{'tag_name':'v1.0.0','draft':False},{'tag_name':'v1.1.0-rc.1','draft':False}]):
            self.assertEqual(p.previous_version(self.m),'1.1.0-rc.1')
        self.assertEqual(p.channel(self.m['version']),'rc')

    def test_draft_reuses_only_exact_assets(self):
        body=(self.root/'assets/RELEASE_NOTES.md').read_text()
        r={'tag_name':'v1.1.0','name':'v1.1.0','target_commitish':C,'prerelease':False,'body':body,'id':1,'draft':True}
        a={'name':'RELEASE_NOTES.md','state':'uploaded','digest':'sha256:'+self.m['assets']['RELEASE_NOTES.md']}
        with patch.object(p,'api',return_value=[a]):
            self.assertEqual(p.verify_release(self.m,r),{'RELEASE_NOTES.md'})
            r['draft']=False
            with self.assertRaises(ValueError): p.verify_release(self.m,r)
        r['draft']=True; a['digest']=D
        with patch.object(p,'api',return_value=[a]):
            with self.assertRaises(ValueError): p.verify_release(self.m,r)

    def test_kit_real_names_and_zip_traversal(self):
        out=self.root/'out'; out.mkdir()
        self.assertEqual(smoke.extract_kit(self.root,self.m,out).read_text(),SOURCE)
        zpath=self.root/'assets/xtrapec-1.1.0-installation.zip'
        with zipfile.ZipFile(zpath,'a') as z:z.writestr('../bad','bad')
        self.m['assets'][zpath.name]=p.sha(zpath)
        with self.assertRaises(ValueError): smoke.extract_kit(self.root,self.m,out)

    def test_manifest_digest_and_platform(self):
        raw=json.dumps({'config':{},'layers':[]}).encode()
        good=json.dumps({'config':{'digest':D},'layers':[{'digest':D}]}).encode()
        d='sha256:'+hashlib.sha256(good).hexdigest()
        with patch.object(p,'raw_manifest',return_value=good):
            p.check_manifest('image',d,d,None)
            with self.assertRaises(ValueError): p.check_manifest('image',d,D,None)
        index=json.dumps({'manifests':[{'digest':D,'platform':{'os':'linux','architecture':'amd64'}}]}).encode()
        i='sha256:'+hashlib.sha256(index).hexdigest()
        with patch.object(p,'raw_manifest',return_value=index): p.check_manifest('image',i,D,None)
        with patch.object(p,'raw_manifest',return_value=raw):
            with self.assertRaises(ValueError): p.check_manifest('image',d,d,None)

    def test_ci_uses_merged_pr_not_merge_commit_gitguardian(self):
        names=('scope','backend','frontend','docs-and-compose','public-ci-gate')
        r={'head_sha':C,'head_branch':'stable','event':'push','repository':{'id':p.REPO_ID},'path':'.github/workflows/ci.yaml','status':'completed','conclusion':'success'}
        jobs={'jobs':[{'name':n,'status':'completed','conclusion':'success'} for n in names]}
        prs=[{'merged_at':'now','merge_commit_sha':C,'base':{'ref':'stable'},'head':{'sha':'c'*40}}]
        gg={'check_runs':[{'name':'GitGuardian Security Checks','app':{'id':46505},'status':'completed','conclusion':'success'}]}
        with patch.object(p,'api',side_effect=[r,jobs,prs,gg]): p.check_ci(self.m)
        jobs['jobs'].pop()
        with patch.object(p,'api',side_effect=[r,jobs]):
            with self.assertRaises(ValueError): p.check_ci(self.m)

    def test_smoke_config_rejects_host_mounts_and_worker(self):
        project='synthetic'; proxy='synthetic-proxy'; expected=smoke.refs(self.m)
        mount={'db':{'postgres_data':'/var/lib/postgresql/data'},'api':{'mail_data':'/data/mail','backup_data':'/data/backups'},'migrate':{},'web':{}}
        cfg={'name':project,'networks':{'appnet':{'name':project+'_appnet','internal':True},'proxy':{'name':proxy,'external':True}},
             'volumes':{n:{'name':project+'_'+n} for n in ('postgres_data','mail_data','backup_data')},'services':{}}
        for n,(ref,_) in expected.items():
            cfg['services'][n]={'image':ref,'platform':'linux/amd64','cap_drop':['ALL'],'security_opt':['no-new-privileges:true'],
              'networks':{'appnet':{},**({'proxy':{}} if n=='web' else {})},'volumes':[{'type':'volume','source':a,'target':b} for a,b in mount[n].items()],
              'environment':{'DATABASE_MODE':'integrated','POSTGRES_HOST':'db',**{k:'false' for k in ('BACKUP_ENABLED','BACKUP_RESTORE_ENABLED','PROVIDER_RETENTION_ENABLED','UPDATE_AUTO_CHECK','HOST_STORAGE_MONITOR_ENABLED')}}}
        smoke.verify_config(cfg,self.m,project,proxy,expected)
        cfg['services']['api']['volumes'].append({'type':'bind','source':'/','target':'/host'})
        with self.assertRaises(ValueError): smoke.verify_config(cfg,self.m,project,proxy,expected)
        cfg['services']['api']['volumes'].pop();cfg['services']['worker']={}
        with self.assertRaises(ValueError): smoke.verify_config(cfg,self.m,project,proxy,expected)


    def test_partial_draft_resume_and_idempotent_closeout(self):
        from contextlib import ExitStack
        old_commit='e'*40; old_digest='sha256:'+'f'*64
        tag='v1.1.0'; v='1.1.0'; body=(self.root/'assets/RELEASE_NOTES.md').read_text()
        r={'tag_name':tag,'name':tag,'target_commitish':C,'prerelease':False,'body':body,'id':2,'draft':True}
        prior={'tag_name':'v1.0.0','draft':False}
        git_tags={'v1.0.0':old_commit,tag:C,'stable':old_commit,'latest':old_commit}
        imgs={}
        for part in self.m['images']:
            repo=p.image_repo(part)
            for k,value in [('1.0.0',old_digest),(v,D),('stable',old_digest),('latest',old_digest)]: imgs[(repo,k)]=value
        present={'RELEASE_NOTES.md'}; writes=[]
        def api(path,method='GET',payload=None,pages=False):
            if path.endswith('/assets?per_page=100'):
                return [{'name':n,'state':'uploaded','digest':'sha256:'+self.m['assets'][n]} for n in present]
            if path.endswith('/releases/latest'):
                return {'tag_name':tag if not r['draft'] else 'v1.0.0'}
            if path.endswith('/releases/2') and method=='PATCH':
                writes.append('publish'); r['draft']=False; return r
            raise AssertionError(path)
        def run(*args,**kw):
            if args[0]=='gh':
                name=Path(args[4]).name; self.assertNotIn(name,present); present.add(name); writes.append('upload:'+name)
            elif 'push' in args:
                self.assertFalse(r['draft']); self.assertIn('--atomic',args); self.assertTrue(any(str(x).startswith('--force-with-lease=refs/tags/stable:') for x in args)); writes.append('git aliases')
                git_tags.update(stable=C,latest=C)
            elif 'get-url' in args: return ('https://github.com/'+p.REPO+'.git').encode()
            return b''
        def copy(source,dest,*args):
            self.assertFalse(r['draft']); repo,k=dest.rsplit(':',1); self.assertIn(k,('stable','latest')); imgs[(repo,k)]=D; writes.append('alias:'+k)
        def manifest_digest(ref,auth):
            repo,k=ref.rsplit(':',1); return imgs[(repo,k)]
        def smoke_run(*args): self.assertTrue(r['draft']); writes.append('smoke')
        mocks={'check_source':None,'check_ci':None,'check_fresh':None,'check_manifest':None,'create_version_tag':AssertionError('recreated version tag')}
        with ExitStack() as stack:
            for name,value in mocks.items():
                stack.enter_context(patch.object(p,name,side_effect=value if isinstance(value,Exception) else None,return_value=None))
            for name,fn in {'releases':lambda:[prior,r], 'release_for':lambda t:r, 'api':api, 'run':run,
              'tag_commit':lambda n,annotated=False:git_tags.get(n), 'tag_ref':lambda n:{'sha':git_tags[n],'type':'commit'} if n in git_tags else None,
              'observed':lambda repo,k,auth:imgs.get((repo,k)), 'image_digest':manifest_digest, 'copy_image':copy,
              'public_asset':lambda t,n:self.m['assets'][n]}.items(): stack.enter_context(patch.object(p,name,side_effect=fn))
            stack.enter_context(patch.object(smoke,'preflight')); stack.enter_context(patch.object(smoke,'run_smoke',side_effect=smoke_run))
            auth=[self.root/n for n in ('ghcr.json','hub.json','anon.json')]
            p.publish(self.root,self.m,auth)
            self.assertEqual(present,set(self.m['assets'])); self.assertLess(writes.index('smoke'),writes.index('publish'))
            self.assertLess(writes.index('publish'),writes.index('alias:stable')); self.assertEqual(writes.count('git aliases'),1)
            writes.clear(); p.publish(self.root,self.m,auth); self.assertEqual(writes,[])
            imgs[(p.image_repo('api'),'stable')]='sha256:'+'1'*64
            with self.assertRaises(ValueError): p.publish(self.root,self.m,auth)
            self.assertEqual(writes,[])

    def test_ci_tree_equivalence_only(self):
        self.m['ci_commit']='c'*40
        branch={'protected':True,'commit':{'sha':self.m['ci_commit']}}
        with patch.object(p,'api',side_effect=[branch,{'tree':{'sha':'d'*40}},{'tree':{'sha':'d'*40}}]):p.check_source(self.m)
        with patch.object(p,'api',side_effect=[branch,{'tree':{'sha':'d'*40}},{'tree':{'sha':'e'*40}}]):
            with self.assertRaises(ValueError):p.check_source(self.m)


if __name__=='__main__': unittest.main()
