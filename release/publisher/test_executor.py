"""Synthetic execution tests; no network, keys, Docker, real tags or releases."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from dataclasses import replace
from types import MappingProxyType
from unittest.mock import patch
import executor as e


class FakeBackend:
    def __init__(self):
        self.state = e.State({}, {}, None, None)
        self.writes = []
        self.events = []
        self.fail = None
        self.bad_readback = None
        self.bad_public = None

    def authorize(self, plan, phase):
        self.events.append(('authorize', phase))
        if self.fail == 'auth:' + phase:
            raise ValueError('synthetic authorization failure')

    def verify_sources(self, plan):
        if self.fail == 'sources':
            raise ValueError('synthetic source failure')

    def observe(self, plan):
        if self.bad_readback and self.writes and self.writes[-1] == self.bad_readback:
            return replace(self.state, tags={'unexpected': 'a' * 40})
        return self.state

    def write(self, label):
        self.events.append(('write', label))
        self.writes.append(label)
        if self.fail == label:
            raise OSError('synthetic private diagnostic')

    def create_tag(self, tag, commit, *, annotated):
        self.write('tag:' + tag)
        assert annotated == (tag == e.TAG)
        assert tag not in self.state.tags
        self.state = replace(self.state, tags={**self.state.tags, tag: commit})

    def create_draft(self, tag, title, notes):
        self.write('draft')
        self.state = replace(self.state, release=e.Release(8, tag, title, True, False,
                            hashlib.sha256(notes).hexdigest(), {}))
        return 8

    def upload_asset(self, release_id, name, path, sha256):
        self.write('asset:' + name)
        assert release_id == self.state.release.id and self.state.release.draft
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sha256
        r = self.state.release
        self.state = replace(self.state, release=replace(r, assets={**r.assets, name: sha256}))

    def copy_image(self, source, destination, digest):
        self.write('copy:' + destination)
        ref = destination.removeprefix('docker.io/')
        assert source.endswith('@' + digest) and ref not in self.state.images
        if ref.endswith(':1.0.0'):
            assert source == 'ghcr.io/fdm91/synthetic-staging@' + digest and self.state.release.draft
        else:
            assert not self.state.release.draft and self.state.latest == e.TAG
        self.state = replace(self.state, images={**self.state.images, ref: digest})

    def public_images(self, plan, refs):
        if self.bad_public == 'images' or (self.bad_public == 'aliases' and refs == plan.aliases):
            return {}
        return {r: self.state.images[r] for r in refs if r in self.state.images}

    def public_smoke(self, plan):
        self.events.append(('smoke', 'public'))
        if self.fail == 'smoke':
            raise ValueError('synthetic runtime failure')
        assert self.state.release.draft and self.state.images == plan.images

    def publish(self, release_id):
        self.write('publish')
        assert ('smoke', 'public') in self.events
        self.state = replace(self.state, release=replace(self.state.release, draft=False), latest=e.TAG)

    def public_release(self, plan):
        return (self.state.release, 'wrong' if self.bad_public == 'release' else self.state.latest,
                self.state.tags.get(e.TAG))

    def public_tags(self, plan):
        return {} if self.bad_public == 'tags' else dict(self.state.tags)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bundle = self.root / 'bundle'; self.bundle.mkdir()
        self.trust = self.root / 'trust.json'
        self.journal = self.root / 'journal.jsonl'
        files = {e.NOTES: b'Synthetic release notes\n', 'sample.json': b'{}\n'}
        for name, raw in files.items():
            (self.bundle / name).write_bytes(raw)
        images = {f'fdm91/xtrapec-{p}:1.0.0': 'sha256:' + hashlib.sha256(p.encode()).hexdigest()
                  for p in ('api', 'web', 'postgres')}
        self.plan = e.Plan('a'*64, 'b'*40, 'c'*40, 'd'*40, 'e'*40, 'f'*64,
                           dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1),
                           MappingProxyType(images), MappingProxyType({n: hashlib.sha256(v).hexdigest()
                                                                        for n, v in files.items()}),
                           'ghcr.io/fdm91/synthetic-staging')
        self.backend = FakeBackend()
        self.approval = patch.object(e, 'verify_approval', return_value=self.plan)
        self.verify = self.approval.start(); self.addCleanup(self.approval.stop)

    def run_engine(self):
        return e.execute(self.backend, bundle=self.bundle, trust=self.trust,
                         approval_sha=self.plan.approval_sha256, controller=self.plan.controller,
                         journal=self.journal)

    def rows(self):
        return [json.loads(x) for x in self.journal.read_text().splitlines()]

    def test_complete_order_and_readback(self):
        self.assertEqual(self.run_engine()['status'], 'SEQUENCE_COMPLETE')
        writes = self.backend.writes
        self.assertEqual(writes[:2], ['tag:v1.0.0', 'draft'])
        self.assertEqual(writes[2:4], ['asset:' + e.NOTES, 'asset:sample.json'])
        self.assertEqual(writes[4:7], ['copy:docker.io/' + r for r in sorted(self.plan.images)])
        self.assertEqual(writes[7:10], ['publish', 'tag:stable', 'tag:latest'])
        self.assertEqual(writes[10:], ['copy:docker.io/' + r for r in sorted(self.plan.aliases)])
        self.assertEqual(self.backend.state.tags, {t:self.plan.source for t in (e.TAG, *e.CHANNELS)})
        self.assertEqual(self.backend.state.images, dict(self.plan.images) | self.plan.aliases)
        self.assertEqual(self.rows()[-1]['phase'], 'closeout')
        self.assertEqual(self.journal.stat().st_mode & 0o777, 0o600)
        self.verify.assert_called_once_with(self.bundle, self.trust, self.plan.approval_sha256, self.plan.controller)

    def test_signature_rejected_before_backend(self):
        self.verify.side_effect = ValueError('synthetic invalid signature')
        with self.assertRaises(ValueError): self.run_engine()
        self.assertEqual(self.backend.events, [])
        self.assertFalse(self.journal.exists())

    def test_preflight_auth_failure(self):
        self.backend.fail = 'auth:preflight'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, [])

    def test_missing_source(self):
        self.backend.fail = 'sources'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, [])

    def test_existing_tag_even_if_identical(self):
        self.backend.state = replace(self.backend.state, tags={e.TAG:self.plan.source})
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, [])

    def test_signed_retained_tag_skips_only_exact_tag_creation(self):
        self.plan = replace(self.plan, retained_tag=('e'*40, 'f'*64))
        self.verify.return_value = self.plan
        self.backend.state = replace(self.backend.state, tags={e.TAG:self.plan.source})
        self.assertEqual(self.run_engine()['status'], 'SEQUENCE_COMPLETE')
        self.assertEqual(self.backend.writes[0], 'draft')
        self.assertNotIn('tag:v1.0.0', self.backend.writes)
        self.assertEqual([(r['state'],r['phase']) for r in self.rows()[:3]],
                         [('begin','verified_bundle'),('verified','preflight'),('verified','retained_git_tag')])
        self.assertEqual(self.backend.state.tags, {t:self.plan.source for t in (e.TAG,*e.CHANNELS)})

    def test_retained_tag_missing_or_wrong_state_blocks_before_write(self):
        self.plan = replace(self.plan, retained_tag=('e'*40, 'f'*64))
        self.verify.return_value = self.plan
        for i, tags in enumerate(({}, {e.TAG:'0'*40}, {e.TAG:self.plan.source,'stable':self.plan.source})):
            self.journal = self.root / ('negative-' + str(i))
            self.backend.state = replace(self.backend.state, tags=tags)
            with self.assertRaises(e.ExecutionBlocked):
                self.run_engine()
            self.assertEqual(self.backend.writes, [])

    def test_existing_registry_alias(self):
        self.backend.state = replace(self.backend.state, images=dict(self.plan.aliases))
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, [])

    def test_existing_release(self):
        self.backend.state = replace(self.backend.state, release=e.Release(8,e.TAG,e.TAG,True,False,'x',{}))
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, [])

    def test_expired(self):
        self.verify.return_value = replace(self.plan, expires=dt.datetime.now(dt.timezone.utc))
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, [])

    def test_asset_tampering(self):
        (self.bundle/'sample.json').write_text('tampered')
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, [])

    def test_tampering_between_preflight_and_upload(self):
        old = self.backend.create_draft
        def changed(*args):
            result = old(*args)
            (self.bundle/'sample.json').write_text('tampered')
            return result
        self.backend.create_draft = changed
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertNotIn('asset:sample.json', self.backend.writes)
        self.assertTrue(self.backend.state.release.draft)

    def test_partial_image_write_stops(self):
        first = 'copy:docker.io/' + sorted(self.plan.images)[0]
        self.backend.fail = first
        with self.assertRaisesRegex(e.ExecutionBlocked, 'publication stopped at exact_image'): self.run_engine()
        self.assertEqual(self.backend.writes[-1], first)
        self.assertTrue(self.backend.state.release.draft)
        self.assertEqual(self.rows()[-2]['state'], 'intent')
        self.assertEqual(self.rows()[-1]['state'], 'blocked_reconciliation_required')
        self.assertNotIn('synthetic private diagnostic', self.journal.read_text())
        # No implicit replay, even after clearing the synthetic failure.
        self.backend.fail = None
        old_writes = list(self.backend.writes)
        with self.assertRaises(FileExistsError): self.run_engine()
        self.assertEqual(self.backend.writes, old_writes)

    def test_bad_readback(self):
        self.backend.bad_readback = 'tag:v1.0.0'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes, ['tag:v1.0.0'])

    def test_smoke_failure_keeps_draft(self):
        self.backend.fail = 'smoke'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertTrue(self.backend.state.release.draft)
        self.assertNotIn('publish', self.backend.writes)

    def test_anonymous_image_failure_keeps_draft(self):
        self.backend.bad_public = 'images'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertTrue(self.backend.state.release.draft)
        self.assertNotIn(('smoke','public'), self.backend.events)

    def test_public_release_readback_failure_prevents_aliases(self):
        self.backend.bad_public = 'release'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes[-1], 'publish')
        self.assertFalse(self.backend.state.release.draft)
        self.assertEqual(self.backend.state.tags, {e.TAG:self.plan.source})

    def test_authorization_loss_stops_aliases(self):
        self.backend.fail = 'auth:git_alias:stable'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.writes[-1], 'publish')

    def test_final_public_alias_drift(self):
        self.backend.bad_public = 'aliases'
        with self.assertRaisesRegex(e.ExecutionBlocked, 'closeout'): self.run_engine()
        self.assertFalse(self.backend.state.release.draft)
        self.assertEqual(self.rows()[-1]['state'], 'blocked_reconciliation_required')

    def test_final_git_alias_drift(self):
        self.backend.bad_public = 'tags'
        with self.assertRaisesRegex(e.ExecutionBlocked, 'closeout'): self.run_engine()

    def test_journal_inside_bundle_rejected(self):
        self.journal = self.bundle / 'journal.jsonl'
        with self.assertRaises(e.ExecutionBlocked): self.run_engine()
        self.assertEqual(self.backend.events, [])

    def test_journal_existing_not_overwritten(self):
        self.journal.write_text('prior')
        with self.assertRaises(FileExistsError): self.run_engine()
        self.assertEqual(self.journal.read_text(),'prior')
        self.assertEqual(self.backend.events, [])

    def transport(self, source=None, dest=None, digest=None):
        ref, pin = next(iter(self.plan.images.items()))
        a = self.root/'src-auth.json'; b = self.root/'dst-auth.json'
        for f in (a,b):
            if not f.exists(): f.write_text('{}'); f.chmod(0o600)
        return e.copy_preserving_digest(self.plan, source or self.plan.staging_repository+'@'+pin,
                   dest or 'docker.io/'+ref, digest or pin, a, b)

    def test_skopeo_exact_command(self):
        ref, pin = next(iter(self.plan.images.items()))
        def fake(cmd, **kw):
            self.assertEqual(cmd[:2], ['/usr/bin/skopeo','copy'])
            self.assertIn('--preserve-digests',cmd)
            self.assertIn('--all',cmd)
            self.assertIn('--src-tls-verify=true',cmd)
            self.assertIn('--dest-tls-verify=true',cmd)
            self.assertEqual(cmd[-2:], ['docker://'+self.plan.staging_repository+'@'+pin,'docker://docker.io/'+ref])
            self.assertNotIn('GH_TOKEN',kw['env'])
            self.assertEqual(kw['stdout'],subprocess.DEVNULL)
            Path(cmd[cmd.index('--digestfile')+1]).write_text(pin+'\n')
            return subprocess.CompletedProcess(cmd,0)
        with patch.object(e.subprocess,'run',side_effect=fake): self.transport()

    def test_skopeo_rejects_monolith(self):
        with patch.object(e.subprocess,'run') as run:
            with self.assertRaises(e.ExecutionBlocked): self.transport(dest='docker.io/fdm91/xtrapec:1.0.0')
            run.assert_not_called()

    def test_skopeo_rejects_floating_source(self):
        with patch.object(e.subprocess,'run') as run:
            with self.assertRaises(e.ExecutionBlocked): self.transport(source=self.plan.staging_repository+':latest')
            run.assert_not_called()

    def test_skopeo_digest_mismatch(self):
        def fake(cmd, **kw):
            Path(cmd[cmd.index('--digestfile')+1]).write_text('sha256:'+'0'*64)
            return subprocess.CompletedProcess(cmd,0)
        with patch.object(e.subprocess,'run',side_effect=fake):
            with self.assertRaises(e.ExecutionBlocked): self.transport()

    def test_skopeo_failure(self):
        with patch.object(e.subprocess,'run',return_value=subprocess.CompletedProcess([],1)):
            with self.assertRaises(e.ExecutionBlocked): self.transport()

    def test_skopeo_unsafe_auth_file(self):
        a=self.root/'src-auth.json';a.write_text('{}');a.chmod(0o644)
        with patch.object(e.subprocess,'run') as run:
            with self.assertRaises(e.ExecutionBlocked): self.transport()
            run.assert_not_called()


if __name__ == '__main__': unittest.main()
