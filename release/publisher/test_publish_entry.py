"""Offline negative/positive tests for the protected writer; no network or credentials."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
import publish_entry as q
import executor as e
import transport as t
import workflow_entry as w


class WriterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.en = {'controller':'a'*40, 'maintainer_id':149594646, 'app_id':5,
                   'installation_id':7, 'exact_rule_id':9, 'input_repository':'ghcr.io/fdm91/synthetic',
                   'input_package_id':3, 'rule_updated_at':{str(x):'2025-01-02T13:14:15.123+01:00' for x in (29362341,29362346,29362347,29362349,9)},
                   'environment_updated_at':'2025-01-02T13:14:15.123+01:00', 'observed_at':dt.datetime.now(dt.timezone.utc).isoformat()}

    def test_enrollment_scope_and_age(self):
        self.assertEqual(q.enrollment(json.dumps(self.en),'a'*40),self.en)
        for delta in ({'controller':'b'*40},{'maintainer_id':0},{'app_id':0},{'exact_rule_id':29362341},
                      {'input_repository':'ghcr.io/other/synthetic'},{'rule_updated_at':{}},
                      {'observed_at':'2000-01-01T00:00:00Z'},{'unexpected':'field'}):
            with self.subTest(delta=delta), self.assertRaises((e.ExecutionBlocked, ValueError)):
                q.enrollment(json.dumps({**self.en,**delta}),'a'*40)

    def test_modification_instant_equivalent_offsets(self):
        for left, right in (
                ('2025-01-02T13:14:15.123+01:00', '2025-01-02T12:14:15.123Z'),
                ('2025-01-01T23:30:00-02:00', '2025-01-02T01:30:00+00:00'),
                ('2025-01-02T12:14:15.123456789Z', '2025-01-02T13:14:15.123456789+01:00'),
                ('2025-01-02T12:14:15.1230Z', '2025-01-02T12:14:15.123Z'),
                ('2025-01-02T12:14:15Z', '2025-01-02T12:14:15.000+00:00')):
            with self.subTest(left=left, right=right):
                self.assertTrue(q.same_modification_instant(left, right))

    def test_modification_instant_no_precision_loss_or_tolerance(self):
        base='2025-01-02T12:14:15.123456789Z'
        for changed in ('2025-01-02T12:14:15.123456788Z',
                        '2025-01-02T12:14:15.124Z', '2025-01-02T12:14:16.123456789Z',
                        '2025-01-02T12:14:15.123456Z', '2025-01-02T12:14:15.123456789+01:00'):
            with self.subTest(changed=changed):
                self.assertFalse(q.same_modification_instant(base, changed))

    def test_modification_instant_invalid_even_if_both_values_equal(self):
        for invalid in (None, 0, '', 't', '2025-01-02T12:14:15',
                        '2025-01-02 12:14:15Z', '2025-02-30T12:14:15Z',
                        '2025-01-02T12:14:60Z', '2025-01-02T12:14:15-00:00',
                        '2025-01-02T12:14:15+01:99', '2025-01-02T12:14:15+24:00',
                        '2025-01-02T12:14:15.1234567890Z', '2025-01-02T12:14:15Z\n'):
            with self.subTest(invalid=invalid), self.assertRaises(e.ExecutionBlocked):
                q.same_modification_instant(invalid, invalid)

    def test_enrollment_rejects_malformed_modification_timestamp(self):
        for changed in ({'environment_updated_at':'2025-01-02T12:14:15'},
                        {'rule_updated_at':{**self.en['rule_updated_at'], '9':'t'}}):
            with self.subTest(changed=changed), self.assertRaises(e.ExecutionBlocked):
                q.enrollment(json.dumps({**self.en, **changed}), 'a'*40)

    def test_environment_modification_instant_and_bypass(self):
        import sys,types
        policy=types.SimpleNamespace(BASE='repos/fdm91/xtrapec-server', ENVIRONMENT='release-production',
                                     check_environment=Mock())
        row={'updated_at':'2025-01-02T12:14:15.123Z','can_admins_bypass':False}
        with patch.dict(sys.modules, {'publisher':policy}):
            q.check_environment(lambda path:row, self.en, admin=True)
            q.check_environment(lambda path:{'updated_at':row['updated_at']}, self.en)
            for changed in ({'updated_at':'2025-01-02T12:14:15.124Z'}, {'updated_at':'t'},
                            {'can_admins_bypass':True}):
                with self.subTest(changed=changed), self.assertRaises(e.ExecutionBlocked):
                    q.check_environment(lambda path:{**row, **changed}, self.en, admin=True)
            with self.assertRaises(e.ExecutionBlocked):
                q.check_environment(lambda path:{'updated_at':row['updated_at']}, self.en, admin=True)

    def test_private_package_permissions(self):
        row={'id':3,'name':'synthetic','package_type':'container','visibility':'private','owner':{'id':149594646}}
        send=Mock(return_value=(200,{'x-oauth-scopes':'read:packages'},json.dumps(row).encode()))
        q.check_package(self.en['input_repository'],'synthetic',3,send=send)
        for scopes in ('','repo','write:packages','read:packages, repo'):
            send.return_value=(200,{'x-oauth-scopes':scopes},json.dumps(row).encode())
            with self.assertRaises(e.ExecutionBlocked):q.check_package(self.en['input_repository'],'synthetic',3,send=send)
        for scopes in ('write:packages','read:packages, write:packages'):
            send.return_value=(200,{'x-oauth-scopes':scopes},json.dumps(row).encode())
            q.check_package(self.en['input_repository'],'synthetic',3,write=True,send=send)
        for scopes in ('read:packages','write:packages, delete:packages','write:packages, repo'):
            send.return_value=(200,{'x-oauth-scopes':scopes},json.dumps(row).encode())
            with self.assertRaises(e.ExecutionBlocked):q.check_package(self.en['input_repository'],'synthetic',3,write=True,send=send)
        send.return_value=(200,{'x-oauth-scopes':'write:packages'},json.dumps({**row,'visibility':'public'}).encode())
        with self.assertRaises(e.ExecutionBlocked):q.check_package(self.en['input_repository'],'synthetic',3,write=True,send=send)

    def test_journal_prior_attempt_blocks(self):
        j=q.RemoteJournal(self.work,self.en,self.work/'auth','synthetic',123)
        with patch.object(q,'check_package'),patch.object(j,'tags',return_value={'input'}):j.preflight()
        with patch.object(q,'check_package'),patch.object(j,'tags',return_value={'input',q.JOURNAL_PREFIX+'previous'}):
            with self.assertRaises(e.ExecutionBlocked):j.preflight()

    def test_journal_real_layout_and_readback(self):
        import shutil
        j=q.RemoteJournal(self.work,self.en,self.work/'auth','synthetic',123)
        journal=self.work/'journal';journal.write_text('{"state":"intent"}\n')
        remote={}; calls=[]
        def run(args, work, **kw):
            calls.append(args[1]); mode=args[1]
            if mode=='list-tags':return json.dumps({'Repository':j.repo,'Tags':['input',*remote]}).encode()
            if mode=='copy' and args[-2].startswith('oci:'):
                root=Path(args[-2][4:].rsplit(':',1)[0]); idx=json.loads((root/'index.json').read_bytes())['manifests'][0]
                manifest=(root/'blobs'/'sha256'/idx['digest'][7:]).read_bytes(); self.assertEqual(t.sha(manifest),idx['digest'])
                row=json.loads(manifest); tag=args[-1].rsplit(':',1)[1]
                remote[tag]=(manifest,{d['digest'][7:]:(root/'blobs'/'sha256'/d['digest'][7:]).read_bytes() for d in [row['config'],*row['layers']]})
                Path(args[args.index('--digestfile')+1]).write_text(idx['digest']);return b''
            if mode=='inspect':return remote[args[-1].rsplit(':',1)[1]][0]
            if mode=='copy' and args[-1].startswith('dir:'):
                dest=Path(args[-1][4:]); manifest,blobs=next(v for v in remote.values() if t.sha(v[0])==args[-2].rsplit('@',1)[1]); (dest/'manifest.json').write_bytes(manifest)
                for name,raw in blobs.items():(dest/name).write_bytes(raw)
                return b''
            raise AssertionError('unexpected command')
        with patch.object(q,'check_package'),patch.object(w,'run',side_effect=run):
            j.preflight();j.persist(journal)
            self.assertEqual(j.sequence,1);self.assertEqual(len(remote),1)
            self.assertEqual(calls.count('copy'),2)
            journal.write_text('{"state":"verified"}\n');j.persist(journal)
            self.assertEqual(j.sequence,2);self.assertEqual(len(remote),2)
            remote[q.JOURNAL_PREFIX+'unexpected']=(b'',{})
            with self.assertRaises(e.ExecutionBlocked):j.persist(journal)

    def test_docs_content_and_negative_paths(self):
        content=b'<html>synthetic</html>'; digest=hashlib.sha256(content).hexdigest()
        site=self.work/'site';site.write_text(''.join(f'{digest}  file{i}.html\n' for i in range(166)))
        sha=hashlib.sha256(site.read_bytes()).hexdigest()
        import io,urllib.error
        class Response(io.BytesIO):
            status=200;headers={'Content-Security-Policy':"default-src 'self'; script-src 'self'",'X-Content-Type-Options':'nosniff'}
            def geturl(self):return self.url
        class Opener:
            def __init__(self):self.urls=[];self.bad=False
            def open(self,url,timeout):
                self.urls.append(url)
                if url.split('https://docs.xtrapec.it/')[1] in q.NEGATIVE:raise urllib.error.HTTPError(url,404,'',{},None)
                r=Response(b'bad' if self.bad else content);r.url=url;return r
        opener=Opener()
        with patch.object(q,'SITE_SHA',sha):
            q.verify_docs(site,opener);self.assertEqual(len(opener.urls),175)
            opener.bad=True
            with self.assertRaises(e.ExecutionBlocked):q.verify_docs(site,opener)
        with self.assertRaises(e.ExecutionBlocked):q.verify_docs(site,opener)

    def app_replies(self, *, public_field=True, tag_write=False):
        expires=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=1)).isoformat()
        perm={'contents':'write','metadata':'read','workflows':'write'}
        app={'id':5,'owner':{'id':149594646},'slug':'synthetic-app','permissions':perm}
        if public_field:app['public']=False
        return [app,[{'id':7}],
                {'id':7,'app_id':5,'account':{'id':149594646},'repository_selection':'selected','permissions':perm,'suspended_at':None},
                {'token':'synthetic','expires_at':expires,'permissions':perm if tag_write else {'contents':'write','metadata':'read'}},
                {'total_count':1,'repositories':[{'id':1492693106}]}]

    def test_app_token_scope(self):
        replies=self.app_replies();perm=replies[0]['permissions']
        res=Mock(returncode=0,stdout=b'x'*256)
        with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',side_effect=replies) as api:
            token,_=q.mint_app(self.en,'synthetic',self.work)
            self.assertEqual(token,'synthetic');self.assertFalse((self.work/'app.pem').exists())
            self.assertEqual(api.call_args_list[3].kwargs['data']['repository_ids'],[1492693106])
            self.assertEqual(api.call_args_list[3].kwargs['data']['permissions'],{'contents':'write','metadata':'read'})
        for bad in ({**replies[0],'public':True},{**replies[0],'public':None},
                    {**replies[0],'permissions':{'contents':'write','metadata':'read'}},
                    {**replies[0],'permissions':{**perm,'administration':'write'}}):
            with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',return_value=bad) as api:
                with self.assertRaises(e.ExecutionBlocked):q.mint_app(self.en,'synthetic',self.work)
                self.assertEqual(api.call_count,1)
                self.assertFalse((self.work/'app.pem').exists())

    def test_app_separate_tag_scope_and_ordinary_scope(self):
        res=Mock(returncode=0,stdout=b'x'*256)
        replies=self.app_replies(tag_write=True)
        with patch.object(q.subprocess, 'run',return_value=res),patch.object(q,'app_api',side_effect=replies) as api:
            token,_=q.mint_app(self.en,'synthetic',self.work,tag_write=True)
            self.assertEqual(token,'synthetic')
            self.assertEqual(api.call_args_list[3].kwargs['data']['permissions'],q.APP_PERMISSIONS)
        # An ordinary token unexpectedly carrying Workflows must be revoked.
        with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',side_effect=[*replies[:4],None]) as api:
            with self.assertRaises(e.ExecutionBlocked):q.mint_app(self.en,'synthetic',self.work)
            self.assertEqual(api.call_args.args,('synthetic','/installation/token'))
            self.assertEqual(api.call_args.kwargs['method'],'DELETE')

    def test_tag_token_revoked_on_success_and_failure(self):
        from types import SimpleNamespace
        plan=SimpleNamespace(source='a'*40)
        for failure in (False,True):
            github=Mock()
            if failure:github.create_tag.side_effect=e.ExecutionBlocked('synthetic')
            with patch.object(q,'mint_app',return_value=('synthetic-tag',None)) as mint,patch.object(t,'GitHub',return_value=github),patch.object(q,'app_api') as api:
                def create():
                    q.create_protected_tag(plan,e.TAG,plan.source,annotated=True,en=self.en,pem='synthetic',work=self.work)
                if failure:
                    with self.assertRaises(e.ExecutionBlocked):create()
                else:create()
                self.assertEqual(mint.call_args.kwargs,{'tag_write':True})
                github.create_tag.assert_called_once_with(plan,e.TAG,plan.source,annotated=True)
                self.assertEqual(api.call_args.args,('synthetic-tag','/installation/token'))
                self.assertEqual(api.call_args.kwargs['method'],'DELETE')
        with patch.object(q,'mint_app') as mint:
            with self.assertRaises(e.ExecutionBlocked):
                q.create_protected_tag(plan,'unapproved',plan.source,annotated=True,en=self.en,pem='synthetic',work=self.work)
            mint.assert_not_called()

    def test_backend_routes_only_tag_to_privileged_writer(self):
        from types import SimpleNamespace
        plan=SimpleNamespace(source='a'*40)
        github=Mock();tag_writer=Mock()
        backend=t.PublicationBackend(github,Mock(),guard=Mock(return_value=None),smoke=Mock(),tag_writer=tag_writer)
        backend.authorize(plan,'exact_git_tag')
        backend.create_tag(e.TAG,plan.source,annotated=True)
        tag_writer.assert_called_once_with(plan,e.TAG,plan.source,annotated=True)
        github.create_tag.assert_not_called()
        backend.create_draft(e.TAG,e.TAG,b'notes')
        github.create_draft.assert_called_once_with(plan,e.TAG,e.TAG,b'notes')

    def test_release_scoped_token_per_operation_and_revocation(self):
        from types import SimpleNamespace
        notes=b'synthetic notes'
        assets={e.NOTES:hashlib.sha256(notes).hexdigest()}
        plan=SimpleNamespace(source='a'*40,assets=assets,expires=q.now()+dt.timedelta(hours=1))
        for operation in ('draft','publish'):
            for failure in (False,True):
                with self.subTest(operation=operation,failure=failure):
                    gh=Mock();gh.tags.return_value={e.TAG:plan.source}
                    gh.release.return_value=(None,None) if operation=='draft' else (
                        e.Release(8,e.TAG,e.TAG,True,False,assets[e.NOTES],assets),None)
                    gh.create_draft.return_value=8
                    call=gh.create_draft if operation=='draft' else gh.publish
                    if failure:call.side_effect=e.ExecutionBlocked('synthetic')
                    with patch.object(q,'mint_app',return_value=('synthetic-scope',None)) as mint,patch.object(t,'GitHub',return_value=gh),patch.object(q,'app_api') as api:
                        def execute():
                            kw={'en':self.en,'pem':'synthetic','work':self.work}
                            return q.create_protected_draft(plan,e.TAG,e.TAG,notes,**kw) if operation=='draft' else q.publish_protected_release(plan,8,**kw)
                        if failure:
                            with self.assertRaises(e.ExecutionBlocked):execute()
                        else:execute()
                        self.assertEqual(mint.call_args.kwargs,{'tag_write':True})
                        self.assertEqual(call.call_count,1)
                        self.assertEqual(api.call_args.args,('synthetic-scope','/installation/token'))
                        self.assertEqual(api.call_args.kwargs['method'],'DELETE')

    def test_release_scope_cannot_modify_unexpected_draft(self):
        from types import SimpleNamespace
        plan=SimpleNamespace(source='a'*40,assets={e.NOTES:'b'*64},expires=q.now()+dt.timedelta(hours=1))
        gh=Mock();gh.tags.return_value={e.TAG:plan.source};gh.release.return_value=(None,None)
        with patch.object(q,'mint_app',return_value=('synthetic-scope',None)),patch.object(t,'GitHub',return_value=gh),patch.object(q,'app_api') as api:
            with self.assertRaises(e.ExecutionBlocked):
                q.publish_protected_release(plan,8,en=self.en,pem='synthetic',work=self.work)
            gh.publish.assert_not_called()
            self.assertEqual(api.call_args.kwargs['method'],'DELETE')

    def test_backend_routes_release_operations_but_not_assets(self):
        from types import SimpleNamespace
        plan=SimpleNamespace(source='a'*40)
        gh=Mock();draft=Mock(return_value=8);publish=Mock()
        backend=t.PublicationBackend(gh,Mock(),guard=Mock(return_value=None),smoke=Mock(),draft_writer=draft,release_writer=publish)
        backend.authorize(plan,'draft')
        self.assertEqual(backend.create_draft(e.TAG,e.TAG,b'notes'),8)
        backend.upload_asset(8,'sample.json',self.work/'sample.json','a'*64)
        backend.publish(8)
        draft.assert_called_once_with(plan,e.TAG,e.TAG,b'notes')
        publish.assert_called_once_with(plan,8)
        gh.create_draft.assert_not_called();gh.publish.assert_not_called()
        gh.upload_asset.assert_called_once_with(plan,8,'sample.json',self.work/'sample.json','a'*64)

    def test_journal_reconciled_attempt_is_retained(self):
        j=q.RemoteJournal(self.work,self.en,self.work/'auth','synthetic',123)
        prior={q.JOURNAL_PREFIX+'synthetic':'sha256:'+'a'*64}
        record={'synthetic':True};plan=object();get=Mock()
        with patch.object(q,'check_package'),patch.object(j,'tags',return_value=set(prior)),patch.object(q.rcv,'verify',return_value=prior) as verify,patch.object(q.rcv,'verify_retained') as retained:
            j.preflight(record,plan,get)
            verify.assert_called_once_with(record,plan,123,get,j.repo,j.auth,j.work,set(prior))
            self.assertEqual(j.expected,set(prior))
            self.assertEqual(j.retained,prior)
            j.closeout()
            retained.assert_called_once_with(prior,j.repo,j.auth,j.work)

    def test_app_missing_public_field_requires_anonymous_denial(self):
        replies=self.app_replies(public_field=False)
        res=Mock(returncode=0,stdout=b'x'*256)
        send=Mock(return_value=(404,{},b'{}'))
        with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',side_effect=replies):
            token,_=q.mint_app(self.en,'synthetic',self.work,send=send)
        self.assertEqual(token,'synthetic')
        self.assertEqual(send.call_args.args,(t.API,'/apps/synthetic-app'))
        self.assertNotIn('Authorization',send.call_args.kwargs['headers'])
        for status in (200,403):
            send.return_value=(status,{},b'{}')
            with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',return_value=replies[0]) as api:
                with self.assertRaises(e.ExecutionBlocked):q.mint_app(self.en,'synthetic',self.work,send=send)
                self.assertEqual(api.call_count,1)
        for slug in (None,'../other','foo?query=1'):
            send.reset_mock()
            with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',return_value={**replies[0],'slug':slug}):
                with self.assertRaises(e.ExecutionBlocked):q.mint_app(self.en,'synthetic',self.work,send=send)
            send.assert_not_called()

    def test_app_rejects_extra_installations(self):
        replies=self.app_replies();res=Mock(returncode=0,stdout=b'x'*256)
        for installs in ([],[{'id':8}],[{'id':7},{'id':8}]):
            with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',side_effect=[replies[0],installs]) as api:
                with self.assertRaises(e.ExecutionBlocked):q.mint_app(self.en,'synthetic',self.work)
                self.assertEqual(api.call_count,2)

    def test_app_revokes_token_on_invalid_scope(self):
        replies=self.app_replies();res=Mock(returncode=0,stdout=b'x'*256)
        replies[-1]={'total_count':2,'repositories':[{'id':1492693106},{'id':1}]}
        with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',side_effect=[*replies,None]) as api:
            with self.assertRaises(e.ExecutionBlocked):q.mint_app(self.en,'synthetic',self.work)
            self.assertEqual(api.call_args.args,('synthetic','/installation/token'))
            self.assertEqual(api.call_args.kwargs['method'],'DELETE')
        with patch.object(q.subprocess,'run',return_value=res),patch.object(q,'app_api',side_effect=[*replies,OSError('synthetic')]):
            with self.assertRaisesRegex(e.ExecutionBlocked,'revocation could not be verified'):
                q.mint_app(self.en,'synthetic',self.work)

    def test_exact_rule_enrollment_and_drift(self):
        import sys,types,copy
        import writer_admin as admin
        policy=types.SimpleNamespace(BASE='repos/fdm91/xtrapec-server',BRANCH_RULE=29362349,
            TAG_RULES={29362341:({'creation'},{'~ALL'}),29362346:({'update','deletion'},{'refs/tags/v*'}),
                       29362347:({'update','deletion'},{'refs/tags/'+x for x in ('stable','latest','develop','stage','alpha','beta','rc')})},
            BRANCHES={'refs/heads/develop','refs/heads/stable','refs/heads/release/*','refs/heads/release/**/*','refs/heads/fix/1.0.0-repository-urls'},
            CHECKS={('public-ci-gate',15368),('GitGuardian Security Checks',46505)})
        rows={}
        for ident,(rules,refs) in policy.TAG_RULES.items():
            rows[ident]={'id':ident,'target':'tag','enforcement':'active','updated_at':'2025-01-02T13:14:15.123+01:00','bypass_actors':[],
                'conditions':{'ref_name':{'include':sorted(refs),'exclude':sorted(q.EXACT_TAGS) if ident==29362341 else []}},
                'rules':[{'type':r} for r in sorted(rules)]}
        rows[9]={**admin.exact_rule(5),'id':9,'updated_at':'2025-01-02T13:14:15.123+01:00'}
        rows[29362349]={'id':29362349,'target':'branch','enforcement':'active','updated_at':'2025-01-02T13:14:15.123+01:00','bypass_actors':[],
            'conditions':{'ref_name':{'include':sorted(policy.BRANCHES),'exclude':[]}},
            'rules':[{'type':'deletion'},{'type':'non_fast_forward'},{'type':'pull_request','parameters':{
                'required_approving_review_count':0,'require_last_push_approval':False,'required_review_thread_resolution':True,'allowed_merge_methods':['merge']}},
                {'type':'required_status_checks','parameters':{'strict_required_status_checks_policy':True,'do_not_enforce_on_create':False,
                    'required_status_checks':[{'context':c,'integration_id':i} for c,i in policy.CHECKS]}}]}
        def get(path):
            return list(rows.values()) if '?' in path else rows[int(path.rsplit('/',1)[1])]
        baseline=copy.deepcopy(rows)
        with patch.dict(sys.modules,{'publisher':policy}):
            q.check_rules(get,self.en,admin=True)
            for row in rows.values():row['updated_at']='2025-01-02T12:14:15.123Z'
            rows[9].pop('bypass_actors');q.check_rules(get,self.en)
            with self.assertRaises(e.ExecutionBlocked):q.check_rules(get,self.en,admin=True)
            rows=copy.deepcopy(baseline);rows[29362341]['conditions']['ref_name']['exclude']=[]
            q.check_rules(get,self.en,admin=True,allow_initial_hold=True)
            with self.assertRaises(e.ExecutionBlocked):q.check_rules(get,self.en)
            with self.assertRaises(e.ExecutionBlocked):q.check_rules(get,self.en,allow_initial_hold=True)
            for ident,field,value in ((9,'bypass_actors',[]),(29362346,'bypass_actors',[{'actor_id':5}]),
                                       (29362349,'updated_at','2025-01-02T12:14:15.124Z'),(29362347,'enforcement','disabled')):
                rows=copy.deepcopy(baseline);rows[ident][field]=value
                with self.assertRaises(e.ExecutionBlocked):q.check_rules(get,self.en,admin=True)
            rows=copy.deepcopy(baseline);rows[9]['conditions']['ref_name']['include'].append('refs/tags/v9.0.0')
            with self.assertRaises(e.ExecutionBlocked):q.check_rules(get,self.en,admin=True)

    def test_local_journal_persistence_failure_prevents_writes(self):
        from test_executor import EngineTests
        case=EngineTests('test_complete_order_and_readback');case.setUp();self.addCleanup(case.doCleanups)
        def persist(path):
            if json.loads(path.read_text().splitlines()[-1])['state']=='intent':
                raise OSError('synthetic remote journal failure')
        with self.assertRaises(e.ExecutionBlocked):
            e.execute(case.backend,bundle=case.bundle,trust=case.trust,approval_sha=case.plan.approval_sha256,
                      controller=case.plan.controller,journal=case.journal,persist_journal=persist)
        self.assertEqual(case.backend.writes,[])



class DiagnosticTests(unittest.TestCase):
    def test_phase_success_and_no_return_value_logged(self):
        import contextlib, io
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            value = q.phase('input_package', lambda: 'never-log-this-return-value')
        self.assertEqual(value, 'never-log-this-return-value')
        self.assertEqual([json.loads(x) for x in log.getvalue().splitlines()], [
            {'status':'CHECK_PHASE','phase':'input_package'},
            {'status':'PASS_PHASE','phase':'input_package'}])

    def test_phase_failure_is_sanitized_and_preserves_exception(self):
        import contextlib, io
        log = io.StringIO(); err = ValueError('synthetic sensitive value /private/path')
        def fail(): raise err
        with contextlib.redirect_stdout(log), self.assertRaises(ValueError) as caught:
            q.phase('rulesets', fail)
        self.assertIs(caught.exception, err)
        out = log.getvalue(); self.assertNotIn(str(err), out)
        row = json.loads(out.splitlines()[-1]); self.assertEqual(row['status'], 'BLOCKED_PHASE')
        self.assertEqual(row['phase'], 'rulesets'); self.assertEqual(row['kind'], 'invalid_value')
        self.assertTrue(row['locations'])
        self.assertTrue(all(x['module'] == 'publish_entry.py' and type(x['line']) is int for x in row['locations']))

    def test_http_status_is_numeric_only(self):
        import contextlib, io
        for message, expected in [('required GET failed (HTTP 403)',403),('required GET failed (HTTP 403) synthetic private suffix',None)]:
            log=io.StringIO()
            with contextlib.redirect_stdout(log), self.assertRaises(ValueError):
                q.phase('approval', Mock(side_effect=ValueError(message)))
            row=json.loads(log.getvalue().splitlines()[-1]);self.assertEqual(row.get('http_status'),expected)
            self.assertNotIn(message,log.getvalue())

    def test_wrapped_http_status_keeps_no_raw_context(self):
        import contextlib, io
        log=io.StringIO()
        def fail():
            try:
                raise e.ExecutionBlocked('unexpected HTTP status 429')
            except e.ExecutionBlocked:
                raise e.ExecutionBlocked('private synthetic context') from None
        with contextlib.redirect_stdout(log), self.assertRaises(e.ExecutionBlocked):
            q.phase('execute',fail)
        row=json.loads(log.getvalue().splitlines()[-1]);self.assertEqual(row['http_status'],429)
        self.assertNotIn('private synthetic context',log.getvalue())

    def test_unknown_phase_never_runs_callable(self):
        callback=Mock()
        with self.assertRaises(e.ExecutionBlocked):q.phase('synthetic unknown phase',callback)
        callback.assert_not_called()


if __name__ == '__main__':unittest.main()
