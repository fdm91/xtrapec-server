"""Synthetic prior-run/OCI evidence, no remote access or real credentials."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import executor as e
import publisher as p
import recovery as r
import transport as t
import workflow_entry as w


def encoded(row):
    return json.dumps(row, sort_keys=True).encode()


def layout(raw):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w', format=tarfile.USTAR_FORMAT) as tar:
        m = tarfile.TarInfo('journal.jsonl'); m.size = len(raw); m.mode = 0o600
        tar.addfile(m, io.BytesIO(raw))
    tar = stream.getvalue()
    cfg = encoded({'architecture':'amd64', 'os':'linux', 'config':{}, 'rootfs':{'type':'layers','diff_ids':[t.sha(tar)]}})
    layer = gzip.compress(tar, mtime=0)
    cd = {'mediaType':w.CONFIG, 'digest':t.sha(cfg), 'size':len(cfg)}
    ld = {'mediaType':'application/vnd.oci.image.layer.v1.tar+gzip', 'digest':t.sha(layer), 'size':len(layer)}
    manifest = encoded({'schemaVersion':2,'mediaType':w.OCI,'config':cd,'layers':[ld]})
    return manifest, {cd['digest'][7:]:cfg, ld['digest'][7:]:layer}


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.work = Path(tmp.name)
        self.plan = SimpleNamespace(controller='b'*40, source='c'*40, approval_sha256='d'*64)
        self.prior_input = b'synthetic input manifest'
        self.record = {'run_id':10, 'controller':'a'*40, 'approval_sha256':'e'*64,
                       'bundle_digest':t.sha(self.prior_input), 'snapshots':{}}
        self.remote = {}; self.raws = []
        raw = b''
        for i, (state, phase) in enumerate(r.STEPS, 1):
            raw += encoded({'approval_sha256':self.record['approval_sha256'], 'controller':self.record['controller'],
                            'source':self.plan.source,'state':state,'phase':phase,'utc':f'2025-01-02T03:04:0{i}+00:00'}) + b'\n'
            tag = r.PREFIX + f'10-{i:04d}-' + hashlib.sha256(raw).hexdigest()[:16]
            self.raws.append(raw); manifest, blobs = layout(raw); self.remote[tag] = (manifest,blobs)
            self.record['snapshots'][tag] = t.sha(manifest)
        self.run = {'id':10,'head_sha':self.record['controller'],'head_branch':'stable','workflow_id':p.WORKFLOW_ID,
                    'path':'.github/workflows/release.yaml','event':'workflow_dispatch','run_attempt':1,
                    'status':'completed','conclusion':'failure','repository':{'id':p.REPO_ID},
                    'head_repository':{'id':p.REPO_ID},'actor':{'id':p.OWNER},'triggering_actor':{'id':p.OWNER}}

    def run_skopeo(self, args, home, **kw):
        if args[1] == 'inspect':
            tag = args[-1].rsplit(':',1)[1]
            if tag == 'input-v1-0-0-' + self.record['approval_sha256'][:20]: return self.prior_input
            return self.remote[tag][0]
        if args[1] == 'copy':
            manifest, blobs = next(v for v in self.remote.values() if t.sha(v[0]) == args[-2].rsplit('@',1)[1])
            dest=Path(args[-1][4:]); (dest/'manifest.json').write_bytes(manifest)
            for name, raw in blobs.items(): (dest/name).write_bytes(raw)
            return b''
        raise AssertionError('unexpected command')

    def verify(self, observed=None):
        with patch.object(w,'run',side_effect=self.run_skopeo):
            return r.verify(self.record,self.plan,11,lambda path:self.run,'ghcr.io/fdm91/synthetic',
                            self.work/'auth',self.work,set(self.remote) if observed is None else observed)

    def test_exact_four_prior_snapshots_verified(self):
        self.assertEqual(self.verify(), self.record['snapshots'])
        with patch.object(w,'run',side_effect=self.run_skopeo):
            r.verify_retained(self.record['snapshots'],'ghcr.io/fdm91/synthetic',self.work/'auth',self.work)

    def test_two_attempt_recovery_reads_all_ten_snapshots(self):
        draft_input=b'synthetic second input'
        draft={'run_id':11,'controller':'f'*40,'approval_sha256':'1'*64,
               'bundle_digest':t.sha(draft_input),'tag_object':'2'*40,'snapshots':{}}
        raw=b''
        for i,(state,phase) in enumerate(r.DRAFT_STEPS,1):
            raw+=encoded({'approval_sha256':draft['approval_sha256'],'controller':draft['controller'],
                          'source':self.plan.source,'state':state,'phase':phase,'utc':f'2025-01-03T03:04:0{i}+00:00'})+b'\n'
            tag=r.PREFIX+f'11-{i:04d}-'+hashlib.sha256(raw).hexdigest()[:16]
            manifest,blobs=layout(raw);self.remote[tag]=(manifest,blobs);draft['snapshots'][tag]=t.sha(manifest)
        self.plan.retained_tag=(draft['tag_object'],draft['approval_sha256'])
        second={**self.run,'id':11,'head_sha':draft['controller']}
        def get(path):return self.run if path.endswith('/10') else second
        def skopeo(args,home,**kw):
            if args[1]=='inspect' and args[-1].endswith('input-v1-0-0-'+draft['approval_sha256'][:20]):
                return draft_input
            return self.run_skopeo(args,home,**kw)
        def verify(observed):
            return r.verify_pair(self.record,draft,self.plan,12,get,'ghcr.io/fdm91/synthetic',self.work/'auth',self.work,observed)
        with patch.object(w,'run',side_effect=skopeo):
            self.assertEqual(verify(set(self.remote)),{**self.record['snapshots'],**draft['snapshots']})
            for bad in (set(self.remote)|{'unexpected'},set(list(self.remote)[:-1])):
                with self.assertRaises(e.ExecutionBlocked):verify(bad)
            with patch.dict(second,{'conclusion':'success'}), self.assertRaises(e.ExecutionBlocked):
                verify(set(self.remote))
            self.plan.retained_tag=('3'*40,draft['approval_sha256'])
            with self.assertRaises(e.ExecutionBlocked):verify(set(self.remote))

    def test_other_journal_inventory_blocks(self):
        for observed in (set(),set(self.remote)|{'unexpected'},set(list(self.remote)[:-1])):
            with self.subTest(observed=observed), self.assertRaises(e.ExecutionBlocked): self.verify(observed)

    def test_prior_identity_or_completion_drift_blocks(self):
        for delta in ({'conclusion':'success'},{'run_attempt':2},{'status':'in_progress'}, {'head_sha':'0'*40}, {'actor':{'id':1}}):
            with self.subTest(delta=delta), patch.dict(self.run,delta), self.assertRaises(e.ExecutionBlocked): self.verify()

    def test_recovery_requires_new_controller_and_manifest(self):
        for delta in ({'controller':self.plan.controller},{'approval_sha256':self.plan.approval_sha256},{'run_id':11}):
            with self.subTest(delta=delta), patch.dict(self.record,delta), self.assertRaises(e.ExecutionBlocked): self.verify()

    def test_prior_input_digest_drift_blocks(self):
        self.prior_input += b'changed'
        with self.assertRaises(e.ExecutionBlocked): self.verify()

    def test_snapshot_manifest_digest_drift_blocks(self):
        first=next(iter(self.remote)); manifest, blobs=self.remote[first]; self.remote[first]=(manifest+b' ',blobs)
        with self.assertRaises(e.ExecutionBlocked): self.verify()

    def test_snapshot_blob_drift_blocks(self):
        first=next(iter(self.remote)); manifest, blobs=self.remote[first]; blob=next(iter(blobs)); blobs[blob]+=b'x'
        with self.assertRaises(e.ExecutionBlocked): self.verify()

    def test_completed_tag_record_is_not_recoverable(self):
        raw=self.raws[-1].replace(b'blocked_reconciliation_required',b'verified'); tag=r.PREFIX+'10-0004-'+hashlib.sha256(raw).hexdigest()[:16]
        with self.assertRaises(e.ExecutionBlocked): r.snapshot_rows(raw,self.raws[-2],tag,4,self.record,self.plan)

    def test_prefix_drift_blocks(self):
        raw=self.raws[-1]; tag=list(self.remote)[-1]
        with self.assertRaises(e.ExecutionBlocked): r.snapshot_rows(raw,b'unrelated',tag,4,self.record,self.plan)

    def test_retained_snapshot_digest_drift_blocks(self):
        first=next(iter(self.remote)); manifest, blobs=self.remote[first]; self.remote[first]=(manifest+b' ',blobs)
        with patch.object(w,'run',side_effect=self.run_skopeo), self.assertRaises(e.ExecutionBlocked):
            r.verify_retained(self.record['snapshots'],'ghcr.io/fdm91/synthetic',self.work/'auth',self.work)


if __name__ == '__main__': unittest.main()
