"""Resolve protected stable CI for a local dossier before invoking the publisher."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import hashlib
import subprocess

import local


def with_stable_ci(plan):
    local.need(type(plan.get('ci_run')) is not int or plan['ci_run'] > 0, 'invalid CI run')
    if 'ci_run' in plan:
        return plan
    source = plan['commit']
    local.need(local.COMMIT.fullmatch(source), 'invalid candidate commit')
    stable = local.api(local.BASE + '/branches/stable')
    target = stable['commit']['sha']
    local.need(stable['protected'] is True, 'stable is not protected')
    local.need(local.run('git', 'remote', 'get-url', 'origin').decode().strip() ==
               'https://github.com/' + local.REPO + '.git', 'wrong local origin')
    local.run('git', 'fetch', '--no-tags', 'origin', 'refs/heads/stable')
    local.need(local.run('git', 'rev-parse', 'FETCH_HEAD').decode().strip() == target,
               'stable moved during readback')
    local.run('git', 'merge-base', '--is-ancestor', source, target)
    source_tree = local.api(local.BASE + '/git/commits/' + source)['tree']['sha']
    stable_tree = local.api(local.BASE + '/git/commits/' + target)['tree']['sha']
    local.need(source_tree == stable_tree, 'candidate has not been integrated into stable')
    runs = local.api(local.BASE + '/actions/workflows/ci.yaml/runs?branch=stable&event=push&status=success&head_sha=' + target)
    exact = [r for r in runs['workflow_runs'] if r['head_sha'] == target and r['conclusion'] == 'success']
    local.need(bool(exact), 'required stable push CI has not passed')
    return {**plan, 'ci_commit': target, 'ci_run': exact[0]['id']}


def stage_local_archives(bundle, manifest):
    """Optionally stage audited OCI archives by immutable digest, after the CI gate."""
    archive_root = bundle / 'oci'
    if not archive_root.exists():
        return
    local.need(archive_root.is_dir() and not archive_root.is_symlink(), 'unsafe OCI directory')
    package = local.api('user/packages/container/xtrapec-release-staging')
    local.need(package['visibility'] == 'private' and local.api('user')['id'] == local.OWNER,
               'staging requires the maintainer private package')
    with tempfile.TemporaryDirectory(prefix='wsl-release-auth-') as tmp:
        auth = Path(tmp) / 'auth.json'
        auth.write_text('{"auths":{}}')
        token = local.run('gh', 'auth', 'token', '--hostname', 'github.com')
        local.run('skopeo', 'login', '--authfile', auth, '--username', 'fdm91', '--password-stdin',
                  'ghcr.io', data=token)
        del token
        for part, image in manifest['images'].items():
            digest = image['digest']
            ref = 'ghcr.io/fdm91/xtrapec-release-staging'
            local.need(image['source'] == ref + '@' + digest, 'unexpected private staging location')
            archive = archive_root / (part + '.tar')
            local.need(archive.is_file() and not archive.is_symlink(), 'missing or unsafe OCI archive')
            source = 'oci-archive:' + str(archive)
            raw = local.run('skopeo', 'inspect', '--raw', source)
            local.need('sha256:' + hashlib.sha256(raw).hexdigest() == digest, 'local OCI archive digest mismatch')
            tag = 'sha-' + digest[7:]
            current = local.observed(ref, tag, auth)
            local.need(current in (None, digest), 'private staging tag collision')
            if current is None:
                local.run('skopeo', 'copy', '--all', '--preserve-digests', '--dest-authfile', auth,
                          source, 'docker://' + ref + ':' + tag, timeout=3600)
            local.check_manifest(image['source'], digest, image['platform_digest'], auth)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dossier', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    for key in ('GH_TOKEN', 'GITHUB_TOKEN', 'GH_DEBUG', 'GH_HOST'):
        os.environ.pop(key, None)
    os.environ.update(GH_HOST='github.com', GH_PROMPT_DISABLED='1', GH_PAGER='cat')
    dossier = args.dossier.absolute()
    local.need(dossier.is_file() and not dossier.is_symlink(), 'unsafe dossier')
    bundle = dossier.parent.resolve()
    local.need(bundle.stat().st_uid == os.getuid() and bundle.stat().st_mode & 0o077 == 0,
               'dossier directory must be private and owned by user')
    manifest = with_stable_ci(local.load(dossier))
    local.verify_inputs(bundle, manifest)
    local.check_source(manifest)
    local.check_ci(manifest)
    if not args.check:
        local.check_fresh(manifest)
        stage_local_archives(bundle, manifest)
    with tempfile.NamedTemporaryFile(mode='w', dir=bundle, prefix='resolved-', suffix='.json') as resolved:
        json.dump(manifest, resolved, indent=2, sort_keys=True)
        resolved.flush()
        args_for_publisher = ['bash', 'scripts/release.sh', resolved.name]
        if args.check:
            args_for_publisher.append('--check')
        return subprocess.call(args_for_publisher)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise SystemExit('STOP: ' + str(exc)) from None
