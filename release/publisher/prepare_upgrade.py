"""Build the public upgrade asset from an already qualified release inventory."""
import argparse
import json
from pathlib import Path

from local import verify_upgrade_manifest


def build_upgrade(release, *, previous=None, tested_from=None):
    """A predecessor can be declared only by the caller who tested that edge."""
    target = release['version']
    digests = {name: image['platform_digest'] for name, image in release['images'].items()}
    if 'postgres' not in digests:
        digests['postgres'] = release['database']['platform_digest']
    metadata = {'format': 1, 'target': target, 'namespace': 'fdm91',
                'releases': {target: {'schema': release['schema'], 'postgres_major': 17,
                                      'images': {'amd64': digests}}}, 'tested_edges': []}
    if tested_from is not None:
        if not previous or previous.get('target') != tested_from or previous.get('namespace') != 'fdm91':
            raise ValueError('Predecessor requires its canonical published manifest')
        source = previous['releases'][tested_from]
        if source['postgres_major'] != 17 or 'amd64' not in source['images']:
            raise ValueError('Predecessor is not a qualified PostgreSQL 17 amd64 release')
        metadata['releases'][tested_from] = source
        metadata['tested_edges'].append({
            'from': tested_from, 'to': target, 'source_schema': source['schema'],
            'source_postgres_major': 17, 'architectures': ['amd64'],
        })
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--tested-from')
    args = parser.parse_args()
    if bool(args.previous) != bool(args.tested_from):
        parser.error('--previous and --tested-from must be provided together')
    release = json.loads(args.inventory.read_text())
    previous = json.loads(args.previous.read_text()) if args.previous else None
    data = build_upgrade(release, previous=previous, tested_from=args.tested_from)
    with args.output.open('x') as out:
        json.dump(data, out, sort_keys=True, indent=2)
        out.write('\n')
    try:
        verify_upgrade_manifest(args.output, release)
    except (ValueError, KeyError, TypeError):
        args.output.unlink()
        raise


if __name__ == '__main__':
    main()
