"""Fail-closed private candidate scan gate; never authorizes publication."""
import hashlib
import json
import re
import sys
import tarfile
from pathlib import Path

COMPONENTS = ('source', 'api', 'web', 'postgres', 'gateway')
MANDATORY = {'CVE-2026-121482', 'GO-2026-5932', 'CVE-2026-35189', 'CVE-2026-107494', 'CVE-2026-140044', 'CVE-2026-84786', 'CVE-2026-120666', 'CVE-2026-84785', 'CVE-2026-120665', 'CVE-2026-120667', 'CVE-2026-123780', 'CVE-2026-119373', 'CVE-2026-119374', 'CVE-2026-119379', 'CVE-2026-97044', 'CVE-2026-97047', 'CVE-2026-97048', 'CVE-2026-97049', 'CVE-2026-97050', 'CVE-2026-97053'}
BLOCKING = {'HIGH', 'CRITICAL', 'UNKNOWN'}
SEVERITIES = BLOCKING | {'LOW', 'MEDIUM'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return isinstance(value, str) and re.fullmatch(r'sha256:[a-f0-9]{64}', value) is not None


def read_json(path):
    value = json.loads(path.read_text())
    require(isinstance(value, dict), 'invalid JSON object')
    return value


def identity(config, config_digest, tag, revision, version):
    require(digest(config_digest) and re.fullmatch(r'[a-f0-9]{40}', revision) and version in ('0.8.3', '1.0.0'), 'invalid candidate identity')
    require(config.get('os') == 'linux' and config.get('architecture') == 'amd64', 'wrong platform')
    labels = config['config']['Labels']
    require(labels['org.opencontainers.image.revision'] == revision and labels['org.opencontainers.image.version'] == version, 'wrong revision/version')
    layers = config['rootfs']['diff_ids']
    require(isinstance(layers, list) and layers and all(digest(x) for x in layers), 'invalid layers')
    return {'tag': tag, 'config_digest': config_digest, 'diff_ids': layers,
            'revision': revision, 'version': version}


def archive_identities(path, tags, revision, version):
    """Hash config bytes from Docker save, not inspect's manifest-list ID.
    No extraction; layer bytes and registry manifests need separate verification.
    """
    with tarfile.open(path, 'r:*') as archive:
        members = archive.getmembers()
        def member(name):
            matches = [m for m in members if m.name == name]
            require(len(matches) == 1 and matches[0].isfile() and matches[0].size <= 8 * 1024 * 1024, 'invalid archive metadata')
            return archive.extractfile(matches[0]).read()
        entries = json.loads(member('manifest.json'))
        require(isinstance(entries, list) and len(entries) == len(tags), 'wrong image count')
        found = {}
        for entry in entries:
            refs = entry['RepoTags']
            require(isinstance(refs, list) and len(refs) == 1 and refs[0] in tags and refs[0] not in found, 'unexpected image tag')
            raw = member(entry['Config'])
            found[refs[0]] = identity(json.loads(raw), 'sha256:' + hashlib.sha256(raw).hexdigest(), refs[0], revision, version)
        require(set(found) == set(tags), 'missing image')
        return found


def check_image(doc, sbom, expected):
    require(doc.get('ArtifactType') == 'container_image', 'wrong scan type')
    meta = doc['Metadata']
    require(meta['Reference'] == expected['tag'] and expected['tag'] in meta['RepoTags'], 'wrong scanned tag')
    require(meta['ImageID'] == expected['config_digest'] and meta['DiffIDs'] == expected['diff_ids'], 'wrong scanned config/layers')
    require(identity(meta['ImageConfig'], meta['ImageID'], expected['tag'], expected['revision'], expected['version']) == expected, 'wrong scanned identity')
    require(sbom.get('bomFormat') == 'CycloneDX' and isinstance(sbom.get('components'), list) and sbom['components'], 'missing SBOM')
    props = sbom['metadata']['component']['properties']
    def values(name):
        return [p['value'] for p in props if p['name'] == 'aquasecurity:trivy:' + name]
    for name, value in (('ImageID', expected['config_digest']), ('Reference', expected['tag']),
                        ('Labels:org.opencontainers.image.revision', expected['revision']),
                        ('Labels:org.opencontainers.image.version', expected['version'])):
        require(values(name) == [value], 'wrong SBOM identity')
    require(sorted(values('DiffID')) == sorted(expected['diff_ids']), 'wrong SBOM layers')


def summarize(directory):
    summary = {}
    try:
        run = read_json(directory / 'candidate-identity.json')
        require(re.fullmatch(r'[a-f0-9]{40}', run['revision']) and run['version'] in ('0.8.3', '1.0.0'), 'wrong candidate identity')
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        run = None
    for component in COMPONENTS:
        try:
            require(run is not None, 'missing candidate identity')
            doc = read_json(directory / f'{component}-scan.json')
            require(type(doc.get('SchemaVersion')) is int and doc['SchemaVersion'] == 2, 'invalid schema')
            require(isinstance(doc.get('Results'), list) and doc['Results'], 'invalid scan')
            count = dict(HIGH=0, CRITICAL=0, UNKNOWN=0, secrets=0, misconfigurations_blocking=0, mandatory=0)
            for row in doc['Results']:
                require(isinstance(row, dict), 'invalid result row')
                for key in ('Vulnerabilities', 'Misconfigurations', 'Secrets'):
                    findings = row.get(key, [])
                    require(isinstance(findings, list), 'invalid findings list')
                    for item in findings:
                        require(isinstance(item, dict), 'invalid finding')
                        if key == 'Secrets':
                            count['secrets'] += 1
                            continue
                        severity = item.get('Severity', 'UNKNOWN')
                        require(isinstance(severity, str) and severity in SEVERITIES, 'invalid severity')
                        if key == 'Vulnerabilities':
                            require(isinstance(item.get('VulnerabilityID'), str) and item['VulnerabilityID'], 'missing vulnerability ID')
                            if severity in BLOCKING:
                                count[severity] += 1
                            if item['VulnerabilityID'] in MANDATORY:
                                count['mandatory'] += 1
                        elif severity in BLOCKING and item.get('Status') != 'PASS':
                            count['misconfigurations_blocking'] += 1
            if component == 'source':
                require(doc.get('ArtifactType') == 'filesystem', 'wrong source scan type')
            else:
                expected = read_json(directory / f'{component}-identity.json')
                require(expected['revision'] == run['revision'] and expected['version'] == run['version'], 'wrong candidate identity')
                check_image(doc, read_json(directory / f'{component}-sbom.cdx.json'), expected)
            summary[component] = count
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            summary[component] = {'status': 'MISSING_OR_INVALID'}
    for key, name in (('smoke', 'smoke-pass.txt'), ('gateway_smoke', 'gateway-smoke-pass.txt')):
        summary[key] = 'PASS' if (directory / name).is_file() and (directory / name).read_text().strip() == 'PASS' else 'NOT_PASS'
    summary['execution_errors'] = bool((directory / 'errors.txt').is_file() and (directory / 'errors.txt').read_text().strip())
    summary['candidate_gate'] = 'PASS_PRIVATE_CANDIDATE_ONLY' if summary['smoke'] == summary['gateway_smoke'] == 'PASS' and not summary['execution_errors'] and all(not any(summary[c].values()) for c in COMPONENTS) else 'BLOCKED'
    summary['public_release'] = 'BLOCKED'
    return summary


def main(args):
    if args[0] == 'record-image':
        _, archive, tag, component, out, revision, version = args
        require(component in COMPONENTS[1:], 'invalid component')
        result = archive_identities(archive, [tag], revision, version)[tag]
        (Path(out) / f'{component}-identity.json').write_text(json.dumps(result, indent=2) + '\n')
        return 0
    if args[0] == 'verify-archive':
        _, archive, out, revision, version, *components = args
        require(components and len(set(components)) == len(components) and set(components) <= set(COMPONENTS[1:]), 'invalid components')
        expected = [read_json(Path(out) / f'{c}-identity.json') for c in components]
        require(archive_identities(archive, [x['tag'] for x in expected], revision, version) == {x['tag']: x for x in expected}, 'archive identity changed after scan')
        return 0
    require(len(args) == 1, 'expected evidence directory')
    directory = Path(args[0])
    report = summarize(directory)
    text = json.dumps(report, indent=2) + '\n'
    (directory / 'candidate-security-summary.json').write_text(text)
    print(text, end='')
    return 0 if report['candidate_gate'] == 'PASS_PRIVATE_CANDIDATE_ONLY' else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
