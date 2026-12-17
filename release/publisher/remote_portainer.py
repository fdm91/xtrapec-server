"""Generate remote-proxy Portainer alternatives from the exact candidate kit.

Run before packing/checksumming the 1.1 release kit. Does not publish, deploy,
change historical assets, or read populated environment files. The existing
local-proxy variants are retained byte-for-byte.
"""
import argparse
import hashlib
import stat
import zipfile
import re
from pathlib import Path, PurePosixPath

VARIANTS = ('integrated', 'external')
PHASES = ('preflight', 'sync')
PORTS = (
    '    ports:\n'
    '      - target: 8080\n'
    '        published: "${APP_HTTP_PORT:-8088}"\n'
    '        host_ip: "${APP_HTTP_BIND:?Set an explicit private Docker host address}"\n'
    '        protocol: tcp\n'
)
ENV = """# Remote reverse proxy only; retain all other matching candidate env settings.
# Set a private address assigned to the Docker host. Never use a wildcard.
# Restrict Docker forwarded traffic to the trusted reverse proxy before deploy.
APP_HTTP_BIND=
APP_HTTP_PORT=8088
COOKIE_SECURE=true
"""


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def render_remote(source):
    """Transform only the web ingress and its network declaration, fail on drift."""
    require(not re.search(r'(?m)^    (?:ports|network_mode):', source),
            'Existing published ports or alternate network mode')
    prefix, marker, web = source.partition('\n  web:\n')
    require(marker and '\n  web:\n' not in web, 'Expected exactly one web service')
    web, marker, tail = web.partition('\nnetworks:\n')
    require(marker, 'Expected networks after web')
    require(not re.search(r'(?m)^  [a-zA-Z0-9_-]+:\s*$', web),
            'Web must be the final service')
    # Support the historical source names, not an arbitrary attached network.
    match = re.search(
        r'(?m)^    networks:\n      appnet: \{\}\n'
        r'      (proxy|ingress):\n        aliases:\n?'
        r'(?:          - [^\n]+\n?|\s*\[[^\n]+\]\n?)', web)
    if not match:
        match = re.search(
            r'(?m)^    networks:\n      appnet: \{\}\n'
            r'      (proxy|ingress):\n        aliases: \[[^\n]+\]\n?', web)
    require(match is not None, 'Unexpected local ingress service layout')
    net = match.group(1)
    web = web[:match.start()] + PORTS + '    networks: [appnet]\n' + web[match.end():]
    network_pattern = rf'(?m)^  {net}:\n    external: true\n    name: [^\n]+\n'
    tail, count = re.subn(network_pattern, '', tail)
    require(count == 1, 'Expected exact external ingress declaration')
    require(not re.search(rf'(?m)^      {net}:|^    networks:.*\b{net}\b', prefix),
            'Another service uses the ingress network')
    result = prefix + '\n  web:\n' + web.rstrip('\n') + '\nnetworks:\n' + tail
    require('XTRAPEC_PROXY_NETWORK' not in result and 'XTRAPEC_PROXY_ALIAS' not in result
            and 'XTRAPEC_WEB_ALIAS' not in result, 'Local ingress reference remains')
    require(len(re.findall(r'(?m)^    ports:', result)) == 1, 'Expected one published web port')
    return result


def generate(candidate):
    """Add remote candidates, refusing overwrites or missing local variants."""
    files = {}
    for kind in VARIANTS:
        for phase in PHASES:
            source = candidate / f'portainer.{kind}.{phase}.yaml'
            require(source.is_file() and not source.is_symlink(), 'Missing local candidate template')
            files[candidate / f'portainer.{kind}.remote.{phase}.yaml'] = render_remote(source.read_text())
    files[candidate / 'env.portainer.remote.example.txt'] = ENV
    require(all(not p.exists() and not p.is_symlink() for p in files), 'Remote candidate already exists')
    for path, content in files.items():
        with path.open('x', encoding='utf-8') as output:
            output.write(content)


def read_members(path):
    with zipfile.ZipFile(path) as archive:
        members = {}
        seen = set()
        size = 0
        for info in archive.infolist():
            name = info.filename
            rel = PurePosixPath(name)
            require(name and not rel.is_absolute() and '\\' not in name
                    and not any(p in ('.','..') for p in rel.parts)
                    and str(rel) == name.rstrip('/') and str(rel) not in seen
                    and not stat.S_ISLNK(info.external_attr >> 16), 'Unsafe ZIP member')
            seen.add(str(rel))
            size += info.file_size
            require(info.file_size <= 16 * 1024 * 1024 and len(seen) <= 1000 and size <= 64 * 1024 * 1024, 'Oversized installation kit')
            if info.is_dir(): continue
            members[name] = archive.read(info)
        require(sum(map(len,members.values())) <= 64 * 1024 * 1024, 'Oversized installation kit')
        return members


def expected_remote(members):
    result = {}
    for kind in VARIANTS:
        for phase in PHASES:
            name = f'portainer.{kind}.{phase}.yaml'
            require(name in members, 'Missing local installation template')
            result[f'portainer.{kind}.remote.{phase}.yaml'] = render_remote(members[name].decode('utf-8')).encode('utf-8')
    result['env.portainer.remote.example.txt'] = ENV.encode('utf-8')
    return result


def verify_installation_zip(path):
    members = read_members(path)
    for name, content in expected_remote(members).items():
        require(members.get(name) == content, 'Missing or modified remote template: ' + name)
    return True


def augment_installation_zip(source, output):
    """Prepare a new candidate before computing external release checksums."""
    require(source.resolve() != output.resolve() and not output.exists() and not output.is_symlink(),
            'Output must be a new candidate ZIP')
    members = read_members(source)
    remote = expected_remote(members)
    require(not (members.keys() & remote.keys()), 'Remote variants already exist')
    members.update(remote)
    # If the kit has an internal checksum index, preserve its format and include
    # every added template. Reject inconsistent original checksums.
    if 'SHA256SUMS.txt' in members:
        index = members['SHA256SUMS.txt'].decode('utf-8')
        seen = set()
        for line in index.splitlines():
            match = re.fullmatch(r'([a-f0-9]{64}) [ *](.+)', line)
            require(match and match[2] in members and match[2] not in seen and match[1] == hashlib.sha256(members[match[2]]).hexdigest(), 'Invalid installation checksum')
            seen.add(match[2])
        members['SHA256SUMS.txt'] = (index.rstrip('\n')+'\n'+''.join(hashlib.sha256(content).hexdigest()+'  '+name+'\n' for name,content in sorted(remote.items()))).encode('utf-8')
    # Preserve original ZIP bytes and modes, including scripts; add only new
    # templates and the checksum index (when present).
    owned = False
    try:
        with zipfile.ZipFile(source) as old, zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as new:
            owned = True
            for info in old.infolist():
                new.writestr(info, b'' if info.is_dir() else members[info.filename])
            for name, content in sorted(remote.items()):
                info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                new.writestr(info, content)
        verify_installation_zip(output)
    except BaseException:
        # Never remove an unrelated pre-existing file (creation uses mode x).
        if owned and output.is_file() and not output.is_symlink(): output.unlink()
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--installation-zip', type=Path, help='Write a new candidate ZIP containing remote variants')
    args = parser.parse_args()
    if args.installation_zip:
        augment_installation_zip(args.candidate, args.installation_zip)
    else:
        generate(args.candidate)
