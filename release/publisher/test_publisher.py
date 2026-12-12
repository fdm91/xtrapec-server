"""Synthetic tests only. No network, repository writes, real keys or approvals."""
import datetime as dt
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import publisher as p

REV = 'a' * 40
NOW = dt.datetime(2026, 12, 12, 12, 0, tzinfo=dt.timezone.utc)

def dump(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True) + '\n', encoding='utf-8')
    return p.sha(path.read_bytes())

def sample_context():
    env = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch',
           'GITHUB_REPOSITORY': p.REPO, 'GITHUB_REPOSITORY_ID': str(p.REPO_ID),
           'GITHUB_ACTOR_ID': str(p.OWNER), 'GITHUB_ACTOR': 'fdm91', 'GITHUB_TRIGGERING_ACTOR': 'fdm91',
           'GITHUB_REF': 'refs/heads/stable', 'GITHUB_REF_PROTECTED': 'true',
           'GITHUB_WORKFLOW_REF': p.REPO+'/.github/workflows/release.yaml@refs/heads/stable',
           'GITHUB_RUN_ATTEMPT': '1', 'RUNNER_ENVIRONMENT': 'github-hosted',
           'RUNNER_OS': 'Linux', 'RUNNER_ARCH': 'X64', 'GITHUB_SHA': REV, 'GITHUB_WORKFLOW_SHA': REV}
    event = {'repository': {'id': p.REPO_ID, 'owner': {'id': p.OWNER}, 'private': False},
             'sender': {'id': p.OWNER}, 'ref': 'stable'}
    return env, event

class ContextTests(unittest.TestCase):
    def test_exact_context(self):
        self.assertEqual(p.context(*sample_context()), REV)

    def test_wrong_context(self):
        for k, value in {'GITHUB_EVENT_NAME':'pull_request', 'GITHUB_REF':'refs/heads/develop',
                         'GITHUB_REPOSITORY_ID':'1', 'GITHUB_ACTOR_ID':'1', 'GITHUB_TRIGGERING_ACTOR':'other',
                         'GITHUB_REF_PROTECTED':'false', 'GITHUB_RUN_ATTEMPT':'2',
                         'RUNNER_ENVIRONMENT':'self-hosted', 'GITHUB_WORKFLOW_SHA':'b'*40,
                         'GITHUB_WORKFLOW_REF':p.REPO+'/.github/workflows/ci.yaml@refs/heads/stable'}.items():
            with self.subTest(field=k):
                env, event = sample_context(); env[k] = value
                with self.assertRaises(ValueError): p.context(env,event)

    def test_fork_and_sender(self):
        for k in ('fork','sender','owner','private','ref'):
            with self.subTest(field=k):
                env,event=sample_context()
                if k=='fork': event['repository']['id']=1
                elif k=='sender': event['sender']['id']=1
                elif k=='owner': event['repository']['owner']['id']=1
                elif k=='private': event['repository']['private']=True
                else: event['ref']='develop'
                with self.assertRaises(ValueError): p.context(env,event)

    def test_missing_context(self):
        env,event=sample_context(); del env['GITHUB_ACTOR_ID']
        with self.assertRaises(ValueError): p.context(env,event)

class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'bundle'; self.root.mkdir()
        self.trust=Path(self.tmp.name)/'trust'; self.trust.mkdir()
        self.key=self.trust/'temporary.pem'
        self.pub=self.trust/'maintainer.pem'
        subprocess.run(['/usr/bin/openssl','genpkey','-algorithm','ED25519','-out',str(self.key)],check=True,capture_output=True)
        subprocess.run(['/usr/bin/openssl','pkey','-in',str(self.key),'-pubout','-out',str(self.pub)],check=True,capture_output=True)
        self.trust_data={'owner_id':p.OWNER,'repository_id':p.REPO_ID,'controller_commit':REV,
                         'docs_commit':'b'*40,'docs_tree':'c'*40,'docs_public_manifest_sha256':'d'*64,
                         'public_key':self.pub.name,'spki_sha256':p.sha(p.openssl(['pkey','-pubin','-outform','DER'],self.pub.read_bytes()))}
        self.trust_path=self.trust/'trust.json';dump(self.trust_path,self.trust_data)
        self.m={'purpose':'xtrapec-release-publication-v4','version':'1.0.0','repository':p.REPO,
                'repository_id':p.REPO_ID,'owner_id':p.OWNER,'source_commit':p.SOURCE,'source_tree':p.SOURCE_TREE,
                'integration_commit':p.INTEGRATION,'integration_tree':p.INTEGRATION_TREE,'images':p.IMAGES.copy(),
                **p.PINS,**{k:self.trust_data[k] for k in ('controller_commit','docs_commit','docs_tree','docs_public_manifest_sha256')},
                'issued_at':'2026-12-12T11:00:00Z','expires_at':'2026-12-12T13:00:00Z','gates':{},'assets':{}}
        # The exact historical pins are replaced only in the test process. Production code has no override.
        fixture_pins={}
        for gate in sorted(p.GATES):
            name=gate+'.json';h=dump(self.root/name,{'synthetic':gate})
            self.m['gates'][gate]={'status':'PASS','file':name,'sha256':h}
            if gate in p.EXACT_EVIDENCE:fixture_pins[gate]=h
        self.mock=patch.object(p,'EXACT_EVIDENCE',fixture_pins);self.mock.start();self.addCleanup(self.mock.stop)
        self.m['assets']['sample.json']=dump(self.root/'sample.json',{'synthetic':'asset'})

    def sign(self):
        h=dump(self.root/'manifest.json',self.m)
        subprocess.run(['/usr/bin/openssl','pkeyutl','-sign','-inkey',str(self.key),'-rawin','-in',str(self.root/'manifest.json'),'-out',str(self.root/'maintainer.sig')],check=True,capture_output=True)
        return h

    def verify(self,h=None,controller=REV,now=NOW):
        return p.verify_bundle(self.root,self.trust_path,h or self.sign(),controller,now)

    def test_valid_is_not_publication(self):
        r=self.verify();self.assertEqual(r['status'],'PASS_SIGNATURE_AND_EVIDENCE_BYTES_ONLY');self.assertEqual(r['public_release'],'BLOCKED')

    def test_manifest_hash(self):
        self.sign()
        with self.assertRaises(ValueError):self.verify('0'*64)

    def test_bad_signature(self):
        h=self.sign();(self.root/'maintainer.sig').write_bytes(b'x'*64)
        with self.assertRaises(ValueError):self.verify(h)

    def test_expired_or_future_or_overlong(self):
        for issued,expires in [('2026-12-12T08:00:00Z','2026-12-12T09:00:00Z'),('2026-12-12T13:00:00Z','2026-12-12T14:00:00Z'),('2026-12-11T00:00:00Z','2026-12-13T00:00:00Z')]:
            with self.subTest(issued=issued):
                self.m['issued_at']=issued;self.m['expires_at']=expires
                with self.assertRaises(ValueError):self.verify()

    def test_wrong_identity(self):
        for k,v in [('repository_id',1),('source_commit','f'*40),('integration_commit','f'*40),('version','1.0.1'),('owner_id',1),('purpose','publish-now')]:
            old=self.m[k];self.m[k]=v
            with self.subTest(field=k),self.assertRaises(ValueError):self.verify()
            self.m[k]=old

    def test_wrong_image(self):
        self.m['images']['fdm91/xtrapec-api:1.0.0']='sha256:'+'f'*64
        with self.assertRaises(ValueError):self.verify()

    def test_exact_three_component_destinations(self):
        self.assertEqual(p.IMAGES, {
            'fdm91/xtrapec-api:1.0.0': p.DIGESTS['api'],
            'fdm91/xtrapec-web:1.0.0': p.DIGESTS['web'],
            'fdm91/xtrapec-postgres:1.0.0': p.DIGESTS['postgres'],
        })
        self.verify()

    def test_retired_monolithic_destination_even_if_signed(self):
        self.m['images']['fdm91/xtrapec:1.0.0'] = p.DIGESTS['api']
        with self.assertRaises(ValueError): self.verify()

    def test_missing_component_even_if_signed(self):
        for name in p.IMAGES:
            self.m['images'] = p.IMAGES.copy()
            del self.m['images'][name]
            with self.subTest(name=name), self.assertRaises(ValueError): self.verify()

    def test_floating_channel_not_an_exact_destination(self):
        self.m['images']['fdm91/xtrapec-api:stable'] = p.DIGESTS['api']
        with self.assertRaises(ValueError): self.verify()

    def test_legacy_manifest_contract_even_if_signed(self):
        self.m['purpose'] = 'xtrapec-release-publication-v3'
        with self.assertRaises(ValueError): self.verify()

    def test_wrong_controller(self):
        with self.assertRaises(ValueError):self.verify(controller='b'*40)

    def test_wrong_docs(self):
        self.m['docs_commit']='e'*40
        with self.assertRaises(ValueError):self.verify()

    def test_private_preview_even_if_trusted(self):
        self.trust_data['docs_commit']=self.m['docs_commit']='3eedf7ed21ffa0b42c79dc6f5c3f5a37297883f7';dump(self.trust_path,self.trust_data)
        with self.assertRaises(ValueError):self.verify()

    def test_wrong_fingerprint(self):
        self.trust_data['spki_sha256']='a'*64;dump(self.trust_path,self.trust_data)
        with self.assertRaises(ValueError):self.verify()

    def test_missing_gate(self):
        del self.m['gates']['measured_dr']
        with self.assertRaises(ValueError):self.verify()

    def test_failed_gate(self):
        self.m['gates']['security_review']['status']='SKIPPED'
        with self.assertRaises(ValueError):self.verify()

    def test_replaced_exact_report_even_if_resigned(self):
        row=self.m['gates']['registry_staging'];row['sha256']=dump(self.root/row['file'],{'synthetic':'replacement'})
        with self.assertRaises(ValueError):self.verify()

    def test_evidence_tampered(self):
        (self.root/'full_qa.json').write_text('tampered')
        with self.assertRaises(ValueError):self.verify()

    def test_asset_tampered(self):
        (self.root/'sample.json').write_text('tampered')
        with self.assertRaises(ValueError):self.verify()

    def test_unlisted_file(self):
        (self.root/'extra').write_text('synthetic')
        with self.assertRaises(ValueError):self.verify()

    def test_symlink(self):
        (self.root/'sample.json').unlink();(self.root/'sample.json').symlink_to(self.pub)
        with self.assertRaises(ValueError):self.verify()

    def test_traversal(self):
        self.m['assets']={'../sample.json':'a'*64}
        with self.assertRaises(ValueError):self.verify()

    def test_no_trust_from_bundle(self):
        h=self.sign();t=self.root/'trust.json';dump(t,self.trust_data)
        with self.assertRaises(ValueError):p.verify_bundle(self.root,t,h,REV,NOW)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):p.strict_json(b'{"a":1,"a":2}')

class ProtectionTests(unittest.TestCase):
    def setUp(self):
        rules={}
        for i,(types,refs) in p.TAG_RULES.items():
            rules[i]={'id':i,'enforcement':'active','target':'tag','bypass_actors':[], 'conditions':{'ref_name':{'include':sorted(refs),'exclude':[]}},'rules':[{'type':t} for t in sorted(types)]}
        rules[p.BRANCH_RULE]={'id':p.BRANCH_RULE,'enforcement':'active','target':'branch','bypass_actors':[], 'conditions':{'ref_name':{'include':sorted(p.BRANCHES),'exclude':[]}},'rules':[{'type':'deletion'},{'type':'non_fast_forward'},{'type':'pull_request','parameters':{'required_approving_review_count':0,'require_last_push_approval':False,'required_review_thread_resolution':True,'allowed_merge_methods':['merge']}},{'type':'required_status_checks','parameters':{'strict_required_status_checks_policy':True,'do_not_enforce_on_create':False,'required_status_checks':[{'context':n,'integration_id':i} for n,i in sorted(p.CHECKS)]}}]}
        self.rules=rules
        self.env={'id':p.ENVIRONMENT_ID,'name':p.ENVIRONMENT,'can_admins_bypass':False,'protection_rules':[{'type':'required_reviewers','prevent_self_review':False,'reviewers':[{'type':'User','reviewer':{'id':p.OWNER}}]}],'deployment_branch_policy':{'protected_branches':False,'custom_branch_policies':True}}
        self.policies={'total_count':1,'branch_policies':[{'name':'stable','type':'branch'}]}
    def get(self,path):
        if 'branch-policies' in path:return self.policies
        if '/environments/' in path:return self.env
        if path.endswith('?per_page=100'):return list(self.rules.values())
        return self.rules[int(path.rsplit('/',1)[1])]
    def test_protections(self):p.check_rules(self.get);p.check_environment(self.get)
    def test_disabled_rule(self):
        self.rules[29362341]['enforcement']='disabled'
        with self.assertRaises(ValueError):p.check_rules(self.get)
    def test_bypass(self):
        self.rules[p.BRANCH_RULE]['bypass_actors']=[{'actor_id':1}]
        with self.assertRaises(ValueError):p.check_rules(self.get)
    def test_missing_bypass_is_deferred_only_in_hosted_probe(self):
        del self.rules[29362341]['bypass_actors']
        with self.assertRaises(ValueError):p.check_rules(self.get)
        deferred=[];p.check_rules(self.get,deferred)
        self.assertEqual(deferred,['ruleset/29362341/bypass_actors'])
    def test_visible_bad_bypass_never_deferred(self):
        for value in (None, {}, [{'actor_id':1}]):
            with self.subTest(value=value):
                self.rules[29362341]['bypass_actors']=value
                with self.assertRaises(ValueError):p.check_rules(self.get,[])
    def test_hidden_environment_flag_requires_admin(self):
        del self.env['can_admins_bypass']
        with self.assertRaises(ValueError):p.check_environment(self.get)
        deferred=[];p.check_environment(self.get,deferred)
        self.assertEqual(deferred,['environment/can_admins_bypass'])
    def test_visible_admin_bypass_never_deferred(self):
        for value in (True, None, 0):
            with self.subTest(value=value):
                self.env['can_admins_bypass']=value
                with self.assertRaises(ValueError):p.check_environment(self.get,[])
    def test_wrong_environment_identity(self):
        self.env['id']=1
        with self.assertRaises(ValueError):p.check_environment(self.get,[])
    def test_wrong_source_app(self):
        self.rules[p.BRANCH_RULE]['rules'][-1]['parameters']['required_status_checks'][0]['integration_id']=1
        with self.assertRaises(ValueError):p.check_rules(self.get)
    def test_tag_hold_scope(self):
        self.rules[29362341]['conditions']['ref_name']['exclude']=['refs/tags/v1.0.0']
        with self.assertRaises(ValueError):p.check_rules(self.get)
    def test_environment_bypass(self):
        self.env['can_admins_bypass']=True
        with self.assertRaises(ValueError):p.check_environment(self.get)
    def test_environment_wrong_reviewer(self):
        self.env['protection_rules'][0]['reviewers'][0]['reviewer']['id']=1
        with self.assertRaises(ValueError):p.check_environment(self.get)
    def test_environment_wrong_branch(self):
        self.policies['branch_policies'][0]['name']='develop'
        with self.assertRaises(ValueError):p.check_environment(self.get)

class QualificationTests(ProtectionTests):
    def setUp(self):
        super().setUp()
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.eventfile=Path(self.tmp.name)/'event.json'
        self.context, event=sample_context();dump(self.eventfile,event)
        self.context['GITHUB_EVENT_PATH']=str(self.eventfile)
        self.context['GITHUB_RUN_ID']='2'
        self.protected_run={'id':2,'head_sha':REV,'head_branch':'stable','workflow_id':p.WORKFLOW_ID,'path':'.github/workflows/release.yaml','event':'workflow_dispatch','run_attempt':1,'repository':{'id':p.REPO_ID},'head_repository':{'id':p.REPO_ID},'actor':{'id':p.OWNER},'triggering_actor':{'id':p.OWNER},'status':'in_progress','conclusion':None}
        self.history=[{'state':'approved','user':{'id':p.OWNER,'login':'fdm91'},'environments':[{'id':p.ENVIRONMENT_ID,'name':p.ENVIRONMENT,'can_admins_bypass':False}]}]
        self.protected_jobs=[{'name':n,'conclusion':c,'status':'completed'} for n,c in {'boundary':'success','guard':'skipped','qualify':'success'}.items()]
        self.branch={'protected':True,'commit':{'sha':REV}}
        self.tags=[];self.releases=[]
        self.run={'id':1,'head_sha':REV,'event':'push','path':'.github/workflows/ci.yaml','status':'completed','conclusion':'success','repository':{'id':p.REPO_ID}}
        self.jobs=[{'name':n,'conclusion':c,'status':'completed'} for n,c in ({k:'success' for k in ('scope','backend','frontend','docs-and-compose','public-ci-gate')}|{k:'skipped' for k in ('locked-api-integration','rclone-integration','push-gateway')}).items()]
        self.clean=True
    def get(self,path):
        if path=='user':return {'id':p.OWNER,'login':'fdm91'}
        if path==p.BASE+'/actions/runs/2':return self.protected_run
        if path==p.BASE+'/actions/runs/2/approvals':return self.history
        if path==p.BASE+'/actions/runs/2/jobs?per_page=100':return {'total_count':len(self.protected_jobs),'jobs':self.protected_jobs}
        if path==p.BASE:return {'id':p.REPO_ID,'owner':{'id':p.OWNER},'private':False}
        if path.endswith('/branches/stable'):return self.branch
        if path.endswith('/tags?per_page=100'):return self.tags
        if path.endswith('/releases?per_page=100'):return self.releases
        if '/actions/runs?' in path:return {'workflow_runs':[self.run]}
        if '/actions/runs/1/jobs?' in path:return {'total_count':len(self.jobs),'jobs':self.jobs}
        return super().get(path)
    def git(self,*a):
        if a==('rev-parse','HEAD'):return REV.encode()+b'\n'
        if a==('status','--porcelain'):return b'' if self.clean else b'M synthetic'
        if a==('rev-parse',p.SOURCE+'^{tree}'):return p.SOURCE_TREE.encode()+b'\n'
        if a==('rev-parse',p.INTEGRATION+'^{tree}'):return p.INTEGRATION_TREE.encode()+b'\n'
        if a==('show',p.SOURCE+':SOURCE_SHA256SUMS.txt'):return b'synthetic manifest'
        if a[0]=='merge-base':return b''
        raise AssertionError('unexpected command')
    def qualify(self):
        with patch.object(p,'git',self.git),patch.dict(p.PINS,{'source_manifest_sha256':p.sha(b'synthetic manifest')}):
            return p.qualify(self.context,self.get)
    def test_exact_qualification_scope(self):
        r=self.qualify();self.assertEqual(r['status'],'PASS_HOSTED_READ_ONLY_PROBE');self.assertEqual(r['public_release'],'BLOCKED');self.assertEqual(r['admin_readback'],'REQUIRED')
    def test_hosted_hidden_fields_do_not_clear_release(self):
        for r in self.rules.values():del r['bypass_actors']
        del self.env['can_admins_bypass']
        r=self.qualify();self.assertEqual(len(r['deferred_admin_fields']),5)
        self.assertEqual(r['admin_readback'],'REQUIRED');self.assertEqual(r['protected_publisher'],'NOT_QUALIFIED')
    def test_missing_other_schema_is_blocking_and_diagnostic(self):
        del self.rules[29362341]['conditions']
        with self.assertRaisesRegex(ValueError,'rulesets: required schema field missing'):self.qualify()
    def test_run_identity_mismatch(self):
        for key,value in [('workflow_id',1),('head_sha','b'*40),('run_attempt',2),('head_branch','develop'),('actor',{'id':1})]:
            old=self.protected_run[key];self.protected_run[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.qualify()
            self.protected_run[key]=old
    def test_missing_or_rejected_approval(self):
        old=self.history;self.history=[]
        with self.assertRaises(ValueError):self.qualify()
        self.history=old;self.history[0]['state']='rejected'
        with self.assertRaises(ValueError):self.qualify()
    def test_wrong_approval(self):
        self.history[0]['user']['id']=1
        with self.assertRaises(ValueError):self.qualify()
    def test_wrong_approved_environment(self):
        self.history[0]['environments'][0]['id']=1
        with self.assertRaises(ValueError):self.qualify()
    def test_approval_admin_bypass(self):
        self.history[0]['environments'][0]['can_admins_bypass']=True
        with self.assertRaises(ValueError):self.qualify()
    def admin(self):
        with patch.dict(p.os.environ,{},clear=True):return p.admin_check(2,REV,self.get)
    def test_admin_requires_completed_run(self):
        with self.assertRaises(ValueError):self.admin()
    def test_admin_success_is_readback_only(self):
        self.protected_run.update(status='completed',conclusion='success')
        r=self.admin();self.assertEqual(r['status'],'PASS_ADMIN_READBACK_ONLY');self.assertEqual(r['public_release'],'BLOCKED')
    def test_admin_cannot_accept_hidden_fields(self):
        self.protected_run.update(status='completed',conclusion='success')
        del self.rules[29362341]['bypass_actors']
        with self.assertRaises(ValueError):self.admin()
    def test_admin_requires_successful_qualify(self):
        self.protected_run.update(status='completed',conclusion='success')
        self.protected_jobs[-1]['conclusion']='skipped'
        with self.assertRaises(ValueError):self.admin()
    def test_admin_never_in_actions(self):
        with patch.dict(p.os.environ,{'GITHUB_ACTIONS':'true'}):
            with self.assertRaises(ValueError):p.admin_check(2,REV,self.get)
    def test_stable_moved(self):
        self.branch['commit']['sha']='b'*40
        with self.assertRaises(ValueError):self.qualify()
    def test_dirty_checkout(self):
        self.clean=False
        with self.assertRaises(ValueError):self.qualify()
    def test_no_exact_ci(self):
        self.run['head_sha']='b'*40
        with self.assertRaises(ValueError):self.qualify()
    def test_skipped_required_job(self):
        self.jobs[0]['conclusion']='skipped'
        with self.assertRaises(ValueError):self.qualify()
    def test_tag_conflict(self):
        self.tags=[{'name':'v1.0.0'}]
        with self.assertRaises(ValueError):self.qualify()
    def test_release_conflict(self):
        self.releases=[{'tag_name':'v1.0.0'}]
        with self.assertRaises(ValueError):self.qualify()

if __name__=='__main__':unittest.main(verbosity=2)
