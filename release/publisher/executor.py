"""First-release execution engine. No CLI, credentials, or live backend enrollment.

The protected workflow must supply a qualified backend; tests use synthetic
state only. A signature verification result alone never authorizes a write.
"""
from dataclasses import dataclass, replace
import datetime as dt
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile
from types import MappingProxyType
from typing import Mapping, Protocol

TAG = 'v1.0.0'
CHANNELS = ('stable', 'latest')
NOTES = 'RELEASE_NOTES.md'


class ExecutionBlocked(RuntimeError):
    """Fixed operation label only; no raw remote responses or credentials."""


def need(ok, message):
    if not ok:
        raise ExecutionBlocked(message)


@dataclass(frozen=True)
class Plan:
    approval_sha256: str
    controller: str
    source: str
    docs_commit: str
    docs_tree: str
    docs_manifest_sha256: str
    expires: dt.datetime
    images: Mapping[str, str]
    assets: Mapping[str, str]
    staging_repository: str
    retained_tag: tuple[str, str] | None = None  # exact annotated object SHA, original approval SHA256

    @property
    def initial_tags(self):
        return {TAG: self.source} if self.retained_tag is not None else {}

    @property
    def aliases(self):
        return {ref.rsplit(':', 1)[0] + ':' + channel: digest
                for ref, digest in self.images.items() for channel in CHANNELS}


def verify_approval(bundle, trust, approval_sha, controller):
    # Use the existing exact, pinned Ed25519 verifier; it authenticates bytes,
    # not semantic gate truth. The backend must enforce the live boundary.
    import publisher as p
    result = p.verify_bundle(bundle, trust, approval_sha, controller)
    need(result['status'] == 'PASS_SIGNATURE_AND_EVIDENCE_BYTES_ONLY', 'approval verifier')
    raw = p.read(bundle / 'manifest.json')
    need(p.sha(raw) == approval_sha, 'approval manifest drift')
    m = p.strict_json(raw)
    need(m['images'] == p.IMAGES and m['source_commit'] == p.SOURCE, 'frozen identity')
    need(NOTES in m['assets'], 'signed release notes missing')
    need(not ({'promotion-plan.json', 'manifest.json', 'maintainer.sig'} & set(m['assets'])),
         'private control file in public assets')
    # Resolve the source only from the already pinned exact private runtime
    # evidence, never from a caller-selected registry or a mutable tag.
    evidence = m['gates']['registry_runtime_smoke']
    runtime_raw = p.read(p.safe_child(bundle, evidence['file']), 32*1024**2)
    need(p.sha(runtime_raw) == evidence['sha256'] == p.EXACT_EVIDENCE['registry_runtime_smoke'],
         'runtime evidence drift')
    runtime = p.strict_json(runtime_raw)
    need(runtime['server'] == p.SOURCE and runtime['status'] == 'PASS_PRIVATE_REGISTRY_RUNTIME_ONLY'
         and runtime['fresh_runtime_smoke'] == 'PASS' and set(runtime['images']) == set(p.DIGESTS),
         'wrong runtime evidence')
    repositories = set()
    for component, digest in p.DIGESTS.items():
        image = runtime['images'][component]
        ref = image['ref']
        need(isinstance(ref, str) and ref.endswith('@' + digest) and image['id'] == digest
             and image['pull'] == image['registry_manifest_and_privacy'] == image['ordered_diffids'] == 'PASS',
             'runtime image identity')
        repositories.add(ref.rsplit('@', 1)[0])
    need(len(repositories) == 1, 'staging repository mismatch')
    staging = repositories.pop()
    need(re.fullmatch(r'ghcr\.io/fdm91/[a-z0-9][a-z0-9._-]{0,99}', staging) is not None,
         'staging namespace mismatch')
    preflight = p.strict_json(p.read(p.safe_child(bundle, m['gates']['tag_and_registry_preflight']['file'])))
    need(isinstance(preflight, dict), 'invalid signed preflight evidence')
    retained_tag = None
    if 'prior_draft_creation_failure' in preflight:
        record = preflight['prior_draft_creation_failure']
        first = preflight.get('prior_tag_creation_failure')
        need(isinstance(record, dict) and isinstance(first, dict), 'missing signed two-attempt reconciliation')
        obj, approval = record.get('tag_object'), record.get('approval_sha256')
        need(isinstance(obj, str) and re.fullmatch(r'[a-f0-9]{40}', obj) is not None
             and isinstance(approval, str) and re.fullmatch(r'[a-f0-9]{64}', approval) is not None
             and approval != approval_sha, 'invalid retained tag identity')
        retained_tag = (obj, approval)
    return Plan(approval_sha, controller, m['source_commit'], m['docs_commit'],
                m['docs_tree'], m['docs_public_manifest_sha256'], p.time_utc(m['expires_at']),
                MappingProxyType(dict(m['images'])), MappingProxyType(dict(m['assets'])), staging, retained_tag)


def hash_asset(path):
    import hashlib
    import stat
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= 2 * 1024**3, 'unsafe asset')
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


@dataclass(frozen=True)
class Release:
    id: int
    tag: str
    title: str
    draft: bool
    prerelease: bool
    notes_sha256: str
    assets: Mapping[str, str]


@dataclass(frozen=True)
class State:
    # Maps contain only present refs, not absent entries or unverified 404s.
    # A qualified backend inventories ALL tags/releases, plus the nine expected
    # registry refs. Unexpected tags/releases, pagination/transport/permission
    # errors or ambiguous absence MUST raise, not return an empty observation.
    tags: Mapping[str, str]
    images: Mapping[str, str]
    release: Release | None
    latest: str | None


class Backend(Protocol):
    """Internal interface; no concrete production backend is enrolled.

    All observations are fresh authenticated readbacks, never write responses.
    authorize must enforce exact protected run/controller, current semantic
    gates (including public HTTPS Docs), writer exclusivity/lock, least privilege,
    exact tag rules and expiry. It must not treat a signed PASS as live proof.
    Verify all immutable tag settings and source manifest/config/layers/private
    GHCR access before any writes. HTTP 401/403/429/5xx are not absence.
    Every mutation is one attempt, creation only for this first release.
    """
    def authorize(self, plan: Plan, phase: str) -> None: ...
    def verify_sources(self, plan: Plan) -> None: ...
    def observe(self, plan: Plan) -> State: ...
    def create_tag(self, tag: str, commit: str, *, annotated: bool) -> None: ...
    def create_draft(self, tag: str, title: str, notes: bytes) -> int: ...
    def upload_asset(self, release_id: int, name: str, path: Path, sha256: str) -> None: ...
    def copy_image(self, source: str, destination: str, digest: str) -> None: ...
    def public_images(self, plan: Plan, refs: Mapping[str, str]) -> Mapping[str, str]: ...
    def public_smoke(self, plan: Plan) -> None: ...
    def publish(self, release_id: int) -> None: ...
    def public_release(self, plan: Plan) -> tuple[Release, str, str]: ...
    def public_tags(self, plan: Plan) -> Mapping[str, str]: ...


class Journal:
    """Private write-ahead record. Never resume from or overwrite a journal."""
    def __init__(self, path, plan, persist=None):
        self.path = path
        self.plan = plan
        self.persist = persist
        self.file = None

    def __enter__(self):
        import stat
        parent = self.path.parent.lstat()
        need(stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.getuid() and parent.st_mode & 0o077 == 0,
             'journal parent must be private')
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        self.file = os.fdopen(fd, 'w', encoding='utf-8')
        try:
            self.record('begin', 'verified_bundle')
            directory = os.open(self.path.parent, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        except BaseException:
            self.file.close()
            raise
        return self

    def record(self, state, phase):
        row = {'approval_sha256': self.plan.approval_sha256, 'controller': self.plan.controller,
               'source': self.plan.source, 'state': state, 'phase': phase,
               'utc': dt.datetime.now(dt.timezone.utc).isoformat()}
        self.file.write(json.dumps(row, sort_keys=True) + '\n')
        self.file.flush()
        os.fsync(self.file.fileno())
        if self.persist is not None:
            self.persist(self.path)

    def __exit__(self, *exc):
        self.file.close()


def execute(backend: Backend, *, bundle: Path, trust: Path, approval_sha: str,
            controller: str, journal: Path, persist_journal=None):
    """Orchestrate real adapter calls only after approval and live preflight.

    First publication or the narrowly signed recovery of an exact verified tag.
    The live boundary must validate both retained journals before execution.
    No replay, draft/image adoption, force, deletion or gate-skipping option.
    The journal must be stored outside the signed bundle and source checkout.
    """
    plan = verify_approval(bundle, trust, approval_sha, controller)
    need(not journal.resolve().is_relative_to(bundle.resolve()), 'journal inside bundle')
    need(not journal.resolve().is_relative_to(Path(__file__).resolve().parents[2]),
         'journal inside controller checkout')
    expected = State(plan.initial_tags, {}, None, None)
    phase = 'preflight'

    def authorize():
        need(dt.datetime.now(dt.timezone.utc) < plan.expires, 'approval expired during execution')
        need(backend.authorize(plan, phase) is None, 'unexpected authorization result')

    def readback():
        need(backend.observe(plan) == expected, 'remote state drift')

    def step(label, action, advance):
        nonlocal phase, expected
        phase = label
        authorize()
        readback()
        log.record('intent', phase)
        authorize()
        result = action()
        expected = advance(expected, result)
        readback()
        log.record('verified', phase)

    def check_public_release():
        public, latest, peeled = backend.public_release(plan)
        need(expected.release is not None and public == expected.release and latest == TAG
             and peeled == plan.source, 'anonymous release mismatch')
        need(backend.public_images(plan, plan.images) == plan.images, 'anonymous exact images mismatch')

    def notes_bytes():
        path = bundle / NOTES
        need(hash_asset(path) == plan.assets[NOTES] and path.stat().st_size <= 1024**2, 'release notes mismatch')
        raw = path.read_bytes()
        import hashlib
        need(hashlib.sha256(raw).hexdigest() == plan.assets[NOTES], 'release notes drift')
        raw.decode('utf-8', errors='strict')
        return raw

    def release_state(s, ident):
        need(type(ident) is int and ident > 0, 'invalid release id')
        return replace(s, release=Release(ident, TAG, TAG, True, False, plan.assets[NOTES], {}))

    with Journal(journal, plan, persist_journal) as log:
        try:
            authorize()
            need(backend.verify_sources(plan) is None, 'unexpected source verification result')
            readback()
            notes = notes_bytes()
            for name, digest in plan.assets.items():
                need(hash_asset(bundle / name) == digest, 'asset drift before first write')
            log.record('verified', phase)
            if plan.retained_tag is None:
                step('exact_git_tag', lambda: backend.create_tag(TAG, plan.source, annotated=True),
                     lambda s, _: replace(s, tags={TAG: plan.source}))
            else:
                phase = 'retained_git_tag'
                authorize()
                readback()
                log.record('verified', phase)
            step('draft', lambda: backend.create_draft(TAG, TAG, notes), release_state)
            for name, digest in sorted(plan.assets.items()):
                def upload():
                    need(hash_asset(bundle / name) == digest, 'asset drift before upload')
                    backend.upload_asset(expected.release.id, name, bundle / name, digest)
                step('asset:' + name, upload,
                     lambda s, _: replace(s, release=replace(s.release, assets={**s.release.assets, name: digest})))
            for ref, digest in sorted(plan.images.items()):
                step('exact_image:' + ref,
                     lambda: backend.copy_image(plan.staging_repository + '@' + digest, 'docker.io/' + ref, digest),
                     lambda s, _: replace(s, images={**s.images, ref: digest}))
            phase = 'public_runtime'
            authorize()
            readback()
            need(backend.public_images(plan, plan.images) == plan.images, 'anonymous exact images mismatch')
            log.record('intent', phase)
            # Must perform the real anonymous fresh-pull + isolated runtime smoke,
            # not reuse the existing private GHCR report or an asserted boolean.
            need(backend.public_smoke(plan) is None, 'unexpected smoke result')
            readback()
            log.record('verified', phase)
            step('publish_release', lambda: backend.publish(expected.release.id),
                 lambda s, _: replace(s, release=replace(s.release, draft=False), latest=TAG))
            phase = 'anonymous_release'
            check_public_release()
            log.record('verified', phase)
            for channel in CHANNELS:
                check_public_release()
                step('git_alias:' + channel,
                     lambda: backend.create_tag(channel, plan.source, annotated=False),
                     lambda s, _: replace(s, tags={**s.tags, channel: plan.source}))
            for ref, digest in sorted(plan.aliases.items()):
                check_public_release()
                repo = ref.rsplit(':', 1)[0]
                step('oci_alias:' + ref,
                     lambda: backend.copy_image('docker.io/' + repo + '@' + digest, 'docker.io/' + ref, digest),
                     lambda s, _: replace(s, images={**s.images, ref: digest}))
            phase = 'closeout'
            authorize()
            readback()
            check_public_release()
            need(backend.public_images(plan, plan.aliases) == plan.aliases, 'anonymous aliases mismatch')
            need(backend.public_tags(plan) == expected.tags, 'anonymous Git aliases mismatch')
            log.record('verified', phase)
            return {'status': 'SEQUENCE_COMPLETE', 'approval_sha256': plan.approval_sha256}
        except Exception:
            log.record('blocked_reconciliation_required', phase)
            raise ExecutionBlocked('publication stopped at ' + phase) from None


def copy_preserving_digest(plan, source, destination, digest, src_auth: Path, dst_auth: Path):
    """Constrained Skopeo transport primitive, not an authorization boundary.

    Only call inside a qualified backend after live exclusivity/preflight and
    write-ahead intent. No CLI entry point. Caller must independently reread
    the destination manifest and its bytes; digestfile is not remote proof.
    """
    import stat
    allowed = {(plan.staging_repository + '@' + d, 'docker.io/' + r, d) for r, d in plan.images.items()}
    allowed |= {('docker.io/' + r.rsplit(':', 1)[0] + '@' + d, 'docker.io/' + r, d)
                for r, d in plan.aliases.items()}
    need((source, destination, digest) in allowed, 'copy destination or digest outside plan')
    for auth in (src_auth, dst_auth):
        st = auth.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_mode & 0o077 == 0,
             'unsafe registry authfile')
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'digest'
        env = {'PATH': '/usr/bin:/bin', 'HOME': tmp, 'XDG_RUNTIME_DIR': tmp,
               'XDG_CONFIG_HOME': tmp, 'LANG': 'C'}
        cmd = ['/usr/bin/skopeo', 'copy', '--all', '--preserve-digests', '--retry-times', '0',
               '--src-tls-verify=true', '--dest-tls-verify=true', '--src-authfile', str(src_auth.resolve()),
               '--dest-authfile', str(dst_auth.resolve()), '--digestfile', str(target),
               'docker://' + source, 'docker://' + destination]
        try:
            result = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, timeout=1800, check=False)
        except (OSError, subprocess.SubprocessError):
            raise ExecutionBlocked('registry copy transport failed') from None
        need(result.returncode == 0 and target.is_file() and not target.is_symlink()
             and target.read_text(encoding='ascii').strip() == digest, 'registry copy digest mismatch')
