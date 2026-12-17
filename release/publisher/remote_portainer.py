"""Generate remote-proxy Portainer alternatives from the exact candidate kit.

Run before packing/checksumming the 1.1 release kit. Does not publish, deploy,
change historical assets, or read populated environment files. The existing
local-proxy variants are retained byte-for-byte.
"""
import argparse
import re
from pathlib import Path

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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    generate(parser.parse_args().candidate)
