#!/usr/bin/env python3
"""xtraPEC 1.0.0 publisher boundary: real read-only probe and signed bundle verification.
No publication, credential provisioning, registry writes or production changes.
A successful verification authenticates assertions, not their underlying semantics.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
from pathlib import Path

REPO = 'fdm91/xtrapec-server'
OWNER = 149594646
REPO_ID = 1492693106
SOURCE = '3962af7fb5b163e882e1c905748a45d4dbbb0266'
SOURCE_TREE = 'a93a1927393218778704bccaf90ea46b933f090b'
INTEGRATION = '8a447a4bc61571443493a4ecc502dbecfa27f21a'
INTEGRATION_TREE = '5698968ec4e4d6a87182ed6ed6c4ae386d2aa1a2'
PINS = {
    'source_manifest_sha256': '7571a904270bd2ec07ac466cd862327ca971f64656e75f59f2ac7bcb1e887c1b',
    'candidate_manifest_sha256': '1d0cfedfc09fee843209a189742271f0499d607240b6fc356cf84c9485b59ca3',
    'kit_manifest_sha256': 'd213c155d954815524b29fb1eca372827cbffaab2a913684af0a9b861a6ce0fe',
}
EXACT_EVIDENCE = {
    'registry_staging': '2af592e06c2b76addc396f0db757cfbd6d9c7b4cd8793845650b50f948fd5380',
    'registry_runtime_smoke': 'ee3923290d6f3d447dfdd1c1f00ec2f6a98070d937de0fc5ab918713522b336f',
}
DIGESTS = {
    'api': 'sha256:c0d1fe31ef671569c25e034d27c5dd4a9586002331c2453778140da6b66f5ea4',
    'web': 'sha256:14655cfd2edd70015cd318d94a7daa86a26007a6ffb573cd785d6b365867e5c9',
    'postgres': 'sha256:d9bc2134f2e5c77a8ced71880078d33846319904e02301c2e7f8d3c98931d696',
}
IMAGES = {f'fdm91/xtrapec-{p}:1.0.0': d for p, d in DIGESTS.items()}
# Only the three component repositories are publication destinations.
GATES = {'full_qa', 'security_review', 'measured_dr', 'provider_acceptance',
         'license_source_delivery', 'public_source_review', 'docs_approval',
         'docs_https', 'protected_execution', 'exclusive_writer',
         'tag_and_registry_preflight', 'fresh_security_evidence',
         'web_bundle_parity', 'technical_review', *EXACT_EVIDENCE}
TAG_RULES = {
    29362341: ({'creation'}, {'~ALL'}),
    29362346: ({'update', 'deletion'}, {'refs/tags/v*'}),
    29362347: ({'update', 'deletion'}, {'refs/tags/' + x for x in ('stable', 'latest', 'develop', 'stage', 'alpha', 'beta', 'rc')}),
}
BRANCH_RULE = 29362349
BRANCHES = {'refs/heads/develop', 'refs/heads/stable', 'refs/heads/release/*', 'refs/heads/release/**/*', 'refs/heads/fix/1.0.0-repository-urls'}
CHECKS = {('public-ci-gate', 15368), ('GitGuardian Security Checks', 46505)}
ENVIRONMENT = 'release-production'
ENVIRONMENT_ID = 30521161405
WORKFLOW_ID = 451210839
BASE = 'repos/' + REPO


def need(ok, message):
    if not ok:
        raise ValueError(message)


def strict_json(raw):
    def pairs(xs):
        d = {}
        for k, v in xs:
            need(k not in d, 'duplicate JSON key')
            d[k] = v
        return d
    def invalid(_):
        raise ValueError('invalid JSON constant')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def hex_value(s, n):
    return isinstance(s, str) and re.fullmatch('[a-f0-9]{' + str(n) + '}', s) is not None


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_child(root, name):
    need(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}', name) is not None, 'unsafe filename')
    return root / name


def checked_file(p, limit):
    st = p.lstat()
    need(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= limit, 'unsafe or oversized file')
    return p


def read(p, limit=1024**2):
    return checked_file(p, limit).read_bytes()


def hash_file(p, limit):
    with checked_file(p, limit).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def time_utc(s):
    need(isinstance(s, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', s) is not None, 'invalid UTC timestamp')
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def openssl(args, raw=None):
    p = subprocess.run(['/usr/bin/openssl', *args], input=raw, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=15, env={'PATH': '/usr/bin:/bin', 'LANG': 'C'})
    need(p.returncode == 0, 'signature/key verification failed')
    return p.stdout


def verify_bundle(root, trust_path, expected_sha, controller, now=None):
    """Trust must be separately enrolled and protected; never trust a bundle-supplied key."""
    need(root.is_dir() and not root.is_symlink(), 'unsafe bundle directory')
    need(not trust_path.is_symlink() and not trust_path.resolve().is_relative_to(root.resolve()), 'trust must be outside bundle')
    trust = strict_json(read(trust_path))
    need(set(trust) == {'owner_id', 'repository_id', 'controller_commit', 'docs_commit', 'docs_tree', 'docs_public_manifest_sha256', 'public_key', 'spki_sha256'}, 'trust fields')
    need(trust['owner_id'] == OWNER and trust['repository_id'] == REPO_ID, 'trust identity')
    raw = read(root / 'manifest.json')
    need(hex_value(expected_sha, 64) and sha(raw) == expected_sha, 'manifest approval hash mismatch')
    m = strict_json(raw)
    keys = {'purpose', 'version', 'repository', 'repository_id', 'owner_id', 'source_commit', 'source_tree', 'integration_commit', 'integration_tree', 'controller_commit', 'docs_commit', 'docs_tree', 'docs_public_manifest_sha256', 'images', 'issued_at', 'expires_at', 'gates', 'assets', *PINS}
    need(set(m) == keys, 'manifest fields')
    fixed = {'purpose': 'xtrapec-release-publication-v4', 'version': '1.0.0', 'repository': REPO,
             'repository_id': REPO_ID, 'owner_id': OWNER, 'source_commit': SOURCE, 'source_tree': SOURCE_TREE,
             'integration_commit': INTEGRATION, 'integration_tree': INTEGRATION_TREE, 'images': IMAGES, **PINS}
    need(all(m[k] == v for k, v in fixed.items()), 'frozen release identity mismatch')
    for k in ('controller_commit', 'docs_commit', 'docs_tree', 'docs_public_manifest_sha256'):
        need(m[k] == trust[k] and hex_value(m[k], 64 if k.endswith('sha256') else 40), 'protected pin mismatch')
    need(m['controller_commit'] == controller, 'controller checkout mismatch')
    need(m['docs_commit'] != '3eedf7ed21ffa0b42c79dc6f5c3f5a37297883f7', 'historical private preview is not approved public docs')
    now = now or dt.datetime.now(dt.timezone.utc)
    issued, expires = time_utc(m['issued_at']), time_utc(m['expires_at'])
    need(issued <= now < expires and dt.timedelta(0) < expires-issued <= dt.timedelta(hours=24), 'approval expired/future/overlong')
    # Authenticate before reading any evidence or assets.
    key = read(safe_child(trust_path.parent, trust['public_key']), 16384)
    der = openssl(['pkey', '-pubin', '-outform', 'DER'], key)
    need(len(der) == 44 and der.startswith(bytes.fromhex('302a300506032b6570032100')) and sha(der) == trust['spki_sha256'], 'Ed25519 trust fingerprint')
    sig = read(root / 'maintainer.sig', 64)
    need(len(sig) == 64, 'invalid signature length')
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / 'manifest').write_bytes(raw); (t / 'key').write_bytes(key); (t / 'sig').write_bytes(sig)
        openssl(['pkeyutl', '-verify', '-pubin', '-inkey', str(t/'key'), '-rawin', '-in', str(t/'manifest'), '-sigfile', str(t/'sig')])
    need(isinstance(m['gates'], dict) and set(m['gates']) == GATES, 'missing/unexpected gate')
    used = {'manifest.json', 'maintainer.sig'}
    for gate, row in m['gates'].items():
        need(isinstance(row, dict) and set(row) == {'status', 'file', 'sha256'} and row['status'] == 'PASS', 'gate not passed')
        name, digest = row['file'], row['sha256']
        p = safe_child(root, name)
        need(name not in used and hex_value(digest, 64), 'duplicate/invalid evidence')
        used.add(name)
        need(hash_file(p, 32*1024**2) == digest, 'gate evidence mismatch')
        if gate in EXACT_EVIDENCE:
            need(digest == EXACT_EVIDENCE[gate], 'wrong exact registry report')
    need(isinstance(m['assets'], dict) and bool(m['assets']), 'missing release assets')
    for name, digest in m['assets'].items():
        p = safe_child(root, name)
        need(name not in used and hex_value(digest, 64), 'duplicate/invalid asset')
        used.add(name)
        need(hash_file(p, 2*1024**3) == digest, 'asset hash mismatch')
    need({p.name for p in root.iterdir()} == used, 'unlisted bundle member')
    return {'status': 'PASS_SIGNATURE_AND_EVIDENCE_BYTES_ONLY', 'manifest_sha256': expected_sha,
            'gates': len(GATES), 'assets': len(m['assets']), 'public_release': 'BLOCKED',
            'protected_publisher': 'NOT_QUALIFIED'}


def context(env, event):
    expected = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch',
                'GITHUB_REPOSITORY': REPO, 'GITHUB_REPOSITORY_ID': str(REPO_ID),
                'GITHUB_ACTOR_ID': str(OWNER), 'GITHUB_ACTOR': 'fdm91', 'GITHUB_TRIGGERING_ACTOR': 'fdm91',
                'GITHUB_REF': 'refs/heads/stable', 'GITHUB_REF_PROTECTED': 'true',
                'GITHUB_WORKFLOW_REF': REPO+'/.github/workflows/release.yaml@refs/heads/stable',
                'GITHUB_RUN_ATTEMPT': '1', 'RUNNER_ENVIRONMENT': 'github-hosted',
                'RUNNER_OS': 'Linux', 'RUNNER_ARCH': 'X64'}
    need(all(env.get(k) == v for k, v in expected.items()), 'unexpected workflow execution context')
    rev = env.get('GITHUB_SHA')
    need(hex_value(rev, 40) and env.get('GITHUB_WORKFLOW_SHA') == rev, 'workflow SHA mismatch')
    need(event['repository']['id'] == REPO_ID and event['repository']['owner']['id'] == OWNER and event['repository']['private'] is False and event['sender']['id'] == OWNER and event['ref'] in ('stable', 'refs/heads/stable'), 'event identity mismatch')
    return rev


def git(*args):
    r = subprocess.run(['git', *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    need(r.returncode == 0, 'Git verification failed')
    return r.stdout


def api(path, *, administrator=False):
    # Only authenticated GETs to the canonical repository; suppress raw errors.
    need(path == BASE or path.startswith(BASE + '/') or (administrator and path == 'user'), 'unexpected API destination')
    env = dict(os.environ)
    env.pop('GH_DEBUG', None)
    env.update(GH_PROMPT_DISABLED='1', GH_PAGER='cat')
    if not administrator:
        need(bool(env.get('GH_TOKEN')), 'read-only job token missing')
    r = subprocess.run(['gh', 'api', '--hostname', 'github.com', '--method', 'GET', '-H', 'Accept: application/vnd.github+json', '-H', 'X-GitHub-Api-Version: 2026-03-10', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, env=env)
    if r.returncode != 0:
        status = re.search(rb'HTTP ([1-5][0-9]{2})', r.stderr)
        raise ValueError('required GET failed (HTTP ' + (status.group(1).decode() if status else 'unknown') + ')')
    return strict_json(r.stdout)


def admin_field(row, key, expected, label, deferred):
    # GitHub hides bypass_actors from callers without ruleset write access.
    # Only the read-only probe may record an unavailable administrative field.
    # Missing, null and non-empty are deliberately different cases.
    if key not in row:
        need(deferred is not None, label + ': administrative field unavailable')
        deferred.append(label)
    else:
        need(type(row[key]) is type(expected) and row[key] == expected, label + ': unexpected administrative value')


def schema_phase(label, func, *args, **kwargs):
    # Only controlled messages and phase names are printed; never raw API data.
    try:
        return func(*args, **kwargs)
    except KeyError:
        raise ValueError(label + ': required schema field missing') from None
    except (ValueError, TypeError, OSError, subprocess.SubprocessError) as exc:
        detail = str(exc) if type(exc) is ValueError else type(exc).__name__
        raise ValueError(label + ': ' + detail) from None


def check_rules(get, deferred=None):
    rows = get(BASE+'/rulesets?per_page=100')
    need(len(rows) == 4 and {r['id'] for r in rows} == {BRANCH_RULE, *TAG_RULES} and all(r['enforcement'] == 'active' for r in rows), 'ruleset inventory mismatch')
    for ident, (types, includes) in TAG_RULES.items():
        r = get(BASE+'/rulesets/'+str(ident))
        admin_field(r, 'bypass_actors', [], 'ruleset/'+str(ident)+'/bypass_actors', deferred)
        need(r['id'] == ident and r['enforcement'] == 'active' and r['target'] == 'tag' and set(r['conditions']['ref_name']['include']) == includes and r['conditions']['ref_name']['exclude'] == [] and {x['type'] for x in r['rules']} == types, 'tag hold mismatch')
    r = get(BASE+'/rulesets/'+str(BRANCH_RULE))
    admin_field(r, 'bypass_actors', [], 'ruleset/'+str(BRANCH_RULE)+'/bypass_actors', deferred)
    need(r['id'] == BRANCH_RULE and r['enforcement'] == 'active' and r['target'] == 'branch' and set(r['conditions']['ref_name']['include']) == BRANCHES and r['conditions']['ref_name']['exclude'] == [], 'branch scope mismatch')
    rules = {x['type']: x.get('parameters', {}) for x in r['rules']}
    need(set(rules) == {'deletion', 'non_fast_forward', 'pull_request', 'required_status_checks'}, 'branch protections mismatch')
    p, c = rules['pull_request'], rules['required_status_checks']
    need(p['required_approving_review_count'] == 0 and p['require_last_push_approval'] is False and p['required_review_thread_resolution'] is True and p['allowed_merge_methods'] == ['merge'] and c['strict_required_status_checks_policy'] is True and c['do_not_enforce_on_create'] is False and {(x['context'], x['integration_id']) for x in c['required_status_checks']} == CHECKS, 'required checks mismatch')


def check_environment(get, deferred=None):
    e = get(BASE+'/environments/'+ENVIRONMENT)
    p = get(BASE+'/environments/'+ENVIRONMENT+'/deployment-branch-policies?per_page=100')
    rules = [r for r in e['protection_rules'] if r['type'] == 'required_reviewers']
    admin_field(e, 'can_admins_bypass', False, 'environment/can_admins_bypass', deferred)
    need(e['id'] == ENVIRONMENT_ID and e['name'] == ENVIRONMENT and len(rules) == 1, 'environment protection mismatch')
    need(rules[0]['prevent_self_review'] is False and [(r['type'], r['reviewer']['id']) for r in rules[0]['reviewers']] == [('User', OWNER)], 'environment reviewer mismatch')
    need(e['deployment_branch_policy'] == {'protected_branches': False, 'custom_branch_policies': True} and p['total_count'] == 1 and len(p['branch_policies']) == 1 and p['branch_policies'][0]['name'] == 'stable' and p['branch_policies'][0]['type'] == 'branch', 'environment scope mismatch')


def check_checkout(rev):
    need(git('rev-parse', 'HEAD').decode().strip() == rev and not git('status', '--porcelain'), 'checkout drift')
    for commit, tree in ((SOURCE, SOURCE_TREE), (INTEGRATION, INTEGRATION_TREE)):
        git('merge-base', '--is-ancestor', commit, rev)
        need(git('rev-parse', commit+'^{tree}').decode().strip() == tree, 'historical source tree mismatch')
    need(sha(git('show', SOURCE+':SOURCE_SHA256SUMS.txt')) == PINS['source_manifest_sha256'], 'frozen source checksum mismatch')


def check_remote(get, rev):
    r = get(BASE)
    need(r['id'] == REPO_ID and r['owner']['id'] == OWNER and r['private'] is False, 'remote repository identity')
    b = get(BASE+'/branches/stable')
    need(b['protected'] is True and b['commit']['sha'] == rev, 'stable moved or unprotected')


def check_approval(get, run_id, rev, deferred=None, completed=False):
    need(type(run_id) is int and run_id > 0 and hex_value(rev, 40), 'invalid run identity')
    r = get(BASE+'/actions/runs/'+str(run_id))
    need(r['id'] == run_id and r['head_sha'] == rev and r['head_branch'] == 'stable'
         and r['workflow_id'] == WORKFLOW_ID and r['path'] == '.github/workflows/release.yaml'
         and r['event'] == 'workflow_dispatch' and r['run_attempt'] == 1
         and r['repository']['id'] == REPO_ID and r['head_repository']['id'] == REPO_ID
         and r['actor']['id'] == OWNER and r['triggering_actor']['id'] == OWNER, 'protected run identity mismatch')
    if completed:
        need(r['status'] == 'completed' and r['conclusion'] == 'success', 'protected run has not passed')
        jobs = get(BASE+'/actions/runs/'+str(run_id)+'/jobs?per_page=100')
        observed = {j['name']: j['conclusion'] for j in jobs['jobs'] if j['status'] == 'completed'}
        need(jobs['total_count'] == len(jobs['jobs']) == len(observed) == 3
             and observed == {'boundary':'success','guard':'skipped','qualify':'success'}, 'protected job evidence mismatch')
    else:
        need(r['status'] in ('in_progress','waiting') and r['conclusion'] is None, 'protected run not active')
    history = get(BASE+'/actions/runs/'+str(run_id)+'/approvals')
    need(isinstance(history, list) and len(history) == 1, 'unexpected review history')
    a = history[0]
    need(a['state'] == 'approved' and a['user']['id'] == OWNER and a['user']['login'] == 'fdm91'
         and len(a['environments']) == 1, 'missing exact maintainer approval')
    e = a['environments'][0]
    need(e['id'] == ENVIRONMENT_ID and e['name'] == ENVIRONMENT, 'wrong approved environment')
    admin_field(e, 'can_admins_bypass', False, 'approval/can_admins_bypass', deferred)


def check_ci(get, rev):
    runs = get(BASE+'/actions/runs?head_sha='+rev+'&event=push&status=success&per_page=100')['workflow_runs']
    verified = [r for r in runs if r['head_sha'] == rev and r['event'] == 'push' and r['path'] == '.github/workflows/ci.yaml' and r['status'] == 'completed' and r['conclusion'] == 'success' and r['repository']['id'] == REPO_ID]
    need(len(verified) > 0, 'exact stable post-merge CI not passed')
    run = max(verified, key=lambda x: x['id'])
    jobs = get(BASE+'/actions/runs/'+str(run['id'])+'/jobs?per_page=100')
    required = {'scope', 'backend', 'frontend', 'docs-and-compose', 'public-ci-gate'}
    private = {'locked-api-integration', 'rclone-integration', 'push-gateway'}
    observed = {j['name']: j['conclusion'] for j in jobs['jobs'] if j['status'] == 'completed'}
    need(jobs['total_count'] == len(jobs['jobs']) == len(observed) == 8 and observed == ({k:'success' for k in required} | {k:'skipped' for k in private}), 'exact stable CI job evidence mismatch')
    return run['id']


def check_holds(get, rev):
    need(get(BASE+'/tags?per_page=100') == [] and get(BASE+'/releases?per_page=100') == [], 'existing tag/release; review before continuing')
    need(get(BASE+'/branches/stable')['commit']['sha'] == rev, 'stable moved during readback')


def qualify(env=os.environ, get=api):
    rev = schema_phase('workflow context', lambda: context(env, strict_json(read(Path(env['GITHUB_EVENT_PATH']), 4*1024**2))))
    raw_id = env.get('GITHUB_RUN_ID', '')
    need(re.fullmatch(r'[1-9][0-9]{0,19}', raw_id) is not None, 'invalid workflow run ID')
    run_id = int(raw_id)
    deferred = []
    schema_phase('checkout and frozen source', check_checkout, rev)
    schema_phase('repository and stable ref', check_remote, get, rev)
    schema_phase('rulesets', check_rules, get, deferred)
    schema_phase('environment', check_environment, get, deferred)
    schema_phase('protected approval', check_approval, get, run_id, rev, deferred)
    ci_run = schema_phase('post-merge CI', check_ci, get, rev)
    schema_phase('tag holds and final ref', check_holds, get, rev)
    return {'status': 'PASS_HOSTED_READ_ONLY_PROBE', 'controller_commit': rev,
            'image_source_commit': SOURCE, 'integration_commit': INTEGRATION, 'stable_ci_run': ci_run,
            'protected_run_id': run_id, 'admin_readback': 'REQUIRED', 'deferred_admin_fields': sorted(deferred),
            'registry_copy': 'NOT_RUN', 'public_release': 'BLOCKED', 'protected_publisher': 'NOT_QUALIFIED'}


def admin_api(path):
    return api(path, administrator=True)


def admin_check(run_id, rev, get=admin_api):
    # Never supply an administrator token to Actions. This command is for the
    # maintainer's authenticated local CLI only and performs GETs exclusively.
    need(not os.environ.get('GITHUB_ACTIONS'), 'administrative readback must be local')
    user = schema_phase('maintainer identity', get, 'user')
    need(user['id'] == OWNER and user['login'] == 'fdm91', 'wrong maintainer identity')
    schema_phase('repository and stable ref', check_remote, get, rev)
    schema_phase('rulesets (full administrative readback)', check_rules, get)
    schema_phase('environment (full administrative readback)', check_environment, get)
    schema_phase('completed protected approval', check_approval, get, run_id, rev, completed=True)
    ci_run = schema_phase('post-merge CI', check_ci, get, rev)
    schema_phase('tag holds and final ref', check_holds, get, rev)
    return {'status': 'PASS_ADMIN_READBACK_ONLY', 'controller_commit': rev, 'protected_run_id': run_id,
            'stable_ci_run': ci_run, 'public_release': 'BLOCKED', 'protected_publisher': 'NOT_QUALIFIED'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='operation', required=True)
    sub.add_parser('qualify')
    admin = sub.add_parser('admin-check')
    admin.add_argument('--run-id', required=True, type=int)
    admin.add_argument('--controller', required=True)
    v = sub.add_parser('verify')
    v.add_argument('--bundle', required=True, type=Path)
    v.add_argument('--trust', required=True, type=Path)
    v.add_argument('--manifest-sha256', required=True)
    v.add_argument('--controller', required=True)
    a = p.parse_args()
    if a.operation == 'qualify':
        result = qualify()
    elif a.operation == 'admin-check':
        result = admin_check(a.run_id, a.controller)
    else:
        result = verify_bundle(a.bundle, a.trust, a.manifest_sha256, a.controller)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    os.umask(0o077)
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as e:
        # Do not log paths, raw evidence, manifest data or subprocess output.
        print(json.dumps({'status': 'BLOCKED', 'reason': str(e) if type(e) is ValueError and not isinstance(e, json.JSONDecodeError) else type(e).__name__, 'public_release': 'BLOCKED'}))
        raise SystemExit(1)
