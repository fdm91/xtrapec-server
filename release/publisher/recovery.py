"""Reviewed first-tag failure and narrowly reconciled draft failure only.

The caller obtains the record from already signature-verified gate evidence.
The original run, input and each immutable journal snapshot are checked live.
"""
import datetime as dt
import gzip
import hashlib
import io
import re
import tarfile
import tempfile
from pathlib import Path

import executor as e
import transport as t
import workflow_entry as w

PREFIX = 'journal-v1-0-0-'
STEPS = (('begin', 'verified_bundle'), ('verified', 'preflight'),
         ('intent', 'exact_git_tag'), ('blocked_reconciliation_required', 'exact_git_tag'))
DRAFT_STEPS = (('begin', 'verified_bundle'), ('verified', 'preflight'),
               ('intent', 'exact_git_tag'), ('verified', 'exact_git_tag'),
               ('intent', 'draft'), ('blocked_reconciliation_required', 'draft'))


def need(ok, message):
    e.need(ok, message)


def record_shape(record, plan, run_id, *, steps=STEPS):
    need(steps in (STEPS, DRAFT_STEPS), 'unknown recovery sequence')
    fields = {'run_id', 'controller', 'approval_sha256', 'bundle_digest', 'snapshots'}
    if steps == DRAFT_STEPS:
        fields.add('tag_object')
    need(isinstance(record, dict) and set(record) == fields, 'invalid reconciled attempt evidence')
    if steps == DRAFT_STEPS:
        need(isinstance(record['tag_object'], str) and re.fullmatch(r'[a-f0-9]{40}', record['tag_object']) is not None,
             'invalid retained tag object')
    previous = record['run_id']
    need(type(previous) is int and 0 < previous < run_id, 'invalid prior run identity')
    need(re.fullmatch(r'[a-f0-9]{40}', record['controller']) is not None
         and record['controller'] != plan.controller
         and re.fullmatch(r'[a-f0-9]{64}', record['approval_sha256']) is not None
         and record['approval_sha256'] != plan.approval_sha256
         and w.DIGEST.fullmatch(record['bundle_digest']) is not None,
         'recovery requires a new signed controller-bound approval')
    snapshots = record['snapshots']
    need(isinstance(snapshots, dict) and len(snapshots) == len(steps), 'prior journal count')
    for i, (tag, digest) in enumerate(sorted(snapshots.items()), 1):
        need(re.fullmatch(PREFIX + str(previous) + '-' + str(i).zfill(4) + r'-[a-f0-9]{16}', tag)
             is not None and w.DIGEST.fullmatch(digest) is not None, 'invalid prior snapshot pin')
    need(len(set(snapshots.values())) == len(steps), 'duplicate prior snapshot digest')
    return snapshots


def snapshot_rows(raw, previous, tag, index, record, plan, *, steps=STEPS):
    need(0 < len(raw) <= 256*1024 and raw.endswith(b'\n') and raw.startswith(previous)
         and hashlib.sha256(raw).hexdigest()[:16] == tag.rsplit('-', 1)[1], 'prior journal bytes differ')
    rows = [t.strict_json(x) for x in raw.splitlines()]
    need(len(rows) == index, 'prior journal record count')
    last = None
    for row, (state, phase) in zip(rows, steps):
        need(isinstance(row, dict) and set(row) == {'approval_sha256', 'controller', 'source', 'state', 'phase', 'utc'}
             and row['approval_sha256'] == record['approval_sha256'] and row['controller'] == record['controller']
             and row['source'] == plan.source and (row['state'], row['phase']) == (state, phase),
             'prior journal identity or phase mismatch')
        stamp = dt.datetime.fromisoformat(row['utc'])
        need(stamp.tzinfo is not None and (last is None or stamp >= last), 'prior journal timestamp mismatch')
        last = stamp


def inspect(repo, auth, work, tag):
    return w.run(['/usr/bin/skopeo', 'inspect', '--raw', '--tls-verify=true', '--authfile', str(auth),
                  'docker://' + repo + ':' + tag], work, timeout=90)


def snapshot_bytes(repo, auth, work, manifest, digest):
    cfg, layer = w.input_manifest(manifest, digest)
    need(layer['mediaType'] == 'application/vnd.oci.image.layer.v1.tar+gzip'
         and layer['size'] <= 1024**2, 'prior journal layer size or media type')
    with tempfile.TemporaryDirectory(prefix='prior-journal-', dir=work) as tmp:
        root = Path(tmp)
        w.run(['/usr/bin/skopeo', 'copy', '--preserve-digests', '--retry-times', '0', '--src-tls-verify=true',
               '--src-authfile', str(auth), 'docker://' + repo + '@' + digest, 'dir:' + str(root)], work, timeout=120)
        need((root/'manifest.json').read_bytes() == manifest, 'prior journal restored manifest mismatch')
        config = t.strict_json(w.verify_blob(root, cfg).read_bytes())
        compressed = w.verify_blob(root, layer).read_bytes()
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as z:
            raw = z.read(512*1024+1)
        need(len(raw) <= 512*1024 and config == {'architecture':'amd64', 'os':'linux', 'config':{},
             'rootfs':{'type':'layers', 'diff_ids':[t.sha(raw)]}}, 'prior journal config or DiffID mismatch')
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:') as tar:
            members = tar.getmembers()
            need(len(members) == 1 and members[0].name == 'journal.jsonl' and members[0].isfile()
                 and not members[0].sparse and 0 < members[0].size <= 256*1024, 'prior journal tar inventory')
            with tar.extractfile(members[0]) as src:
                return src.read()


def verify(record, plan, run_id, get, repo, auth, work, observed, *, steps=STEPS):
    import publisher as p
    snapshots = record_shape(record, plan, run_id, steps=steps)
    need(observed == set(snapshots), 'prior journal inventory differs from signed reconciliation')
    prior = get(p.BASE + '/actions/runs/' + str(record['run_id']))
    need(prior['id'] == record['run_id'] and prior['head_sha'] == record['controller']
         and prior['head_branch'] == 'stable' and prior['workflow_id'] == p.WORKFLOW_ID
         and prior['path'] == '.github/workflows/release.yaml' and prior['event'] == 'workflow_dispatch'
         and prior['run_attempt'] == 1 and prior['status'] == 'completed' and prior['conclusion'] == 'failure'
         and prior['repository']['id'] == p.REPO_ID and prior['head_repository']['id'] == p.REPO_ID
         and prior['actor']['id'] == p.OWNER and prior['triggering_actor']['id'] == p.OWNER,
         'previous protected attempt identity mismatch')
    prior_input = 'input-v1-0-0-' + record['approval_sha256'][:20]
    need(t.sha(inspect(repo, auth, work, prior_input)) == record['bundle_digest'], 'prior signed input changed')
    previous = b''
    for i, (tag, digest) in enumerate(sorted(snapshots.items()), 1):
        manifest = inspect(repo, auth, work, tag)
        raw = snapshot_bytes(repo, auth, work, manifest, digest)
        snapshot_rows(raw, previous, tag, i, record, plan, steps=steps)
        previous = raw
    return dict(snapshots)


def verify_pair(first, draft, plan, run_id, get, repo, auth, work, observed):
    """Only the exact historical first-tag failure followed by a draft failure.
    The new signed approval pins both attempts and the existing tag object.
    Never accept a draft, asset, image, alias or a third journal implicitly.
    """
    a = record_shape(first, plan, run_id)
    b = record_shape(draft, plan, run_id, steps=DRAFT_STEPS)
    need(first['run_id'] < draft['run_id'] and first['controller'] != draft['controller']
         and first['approval_sha256'] != draft['approval_sha256']
         and first['bundle_digest'] != draft['bundle_digest'], 'prior attempt chain mismatch')
    need(plan.retained_tag == (draft['tag_object'], draft['approval_sha256']), 'signed retained tag mismatch')
    need(not set(a) & set(b) and not set(a.values()) & set(b.values())
         and observed == set(a) | set(b), 'unexpected retained journal inventory')
    return {**verify(first, plan, run_id, get, repo, auth, work, set(a)),
            **verify(draft, plan, run_id, get, repo, auth, work, set(b), steps=DRAFT_STEPS)}


def verify_retained(snapshots, repo, auth, work):
    for tag, digest in snapshots.items():
        need(t.sha(inspect(repo, auth, work, tag)) == digest, 'retained journal digest changed')
