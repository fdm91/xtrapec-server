"""Rclone source build provenance and dependency checks."""
import argparse
import pathlib
import sys

BASE = 'e982ff36668f5130d94b4f70409babb3d964df42'
LEGACY = 'golang.org/x/crypto/openpgp'
OTEL = {'go.opentelemetry.io/otel', 'go.opentelemetry.io/otel/metric', 'go.opentelemetry.io/otel/trace'}


def legacy_imports(graph):
    edges = {}
    for line in graph.splitlines():
        row = line.split()
        if not row:
            continue
        if row[0] in edges:
            raise ValueError('duplicate package')
        edges[row[0]] = row[1:]
    if not edges or not any(p.startswith('github.com/rclone/rclone') for p in edges):
        raise ValueError('empty or invalid rclone dependency graph')
    def old(p):
        return p == LEGACY or p.startswith(LEGACY + '/')
    hits = sorted(p for p in edges if old(p))
    # Include the imported path even if a malformed graph omitted its row.
    hits = sorted(set(hits) | {q for deps in edges.values() for q in deps if old(q)})
    parents = sorted((p, q) for p, deps in edges.items() for q in deps if old(q))
    return hits, parents


def buildinfo(text, scope):
    lines = text.splitlines()
    if not lines or not lines[0].endswith(': go1.27.5'):
        raise ValueError('wrong Go version')
    values, mods, main, path = {}, {}, None, None
    for line in lines[1:]:
        parts = line.split()
        if not parts:
            continue
        kind = parts[0]
        if kind == '=>':
            raise ValueError('module replacement')
        if kind == 'mod' and len(parts) >= 3:
            if main is not None:
                raise ValueError('duplicate main module')
            main = parts[1]
        if kind == 'path' and len(parts) == 2:
            path = parts[1]
        if kind == 'dep' and len(parts) >= 3:
            if parts[1] in mods:
                raise ValueError('duplicate module')
            mods[parts[1]] = parts[2]
        if kind == 'build' and len(parts) >= 2 and '=' in parts[1]:
            key, val = parts[1].split('=', 1)
            if key in values:
                raise ValueError('duplicate setting')
            values[key] = val
    expected_path = 'github.com/rclone/rclone' + ('/xtrapec-lab' if scope == 'scoped' else '')
    if main != 'github.com/rclone/rclone' or path != expected_path:
        raise ValueError('wrong main package')
    for key, val in {'GOOS':'linux','GOARCH':'amd64','CGO_ENABLED':'0','vcs.revision':BASE,'vcs.modified':'true'}.items():
        if values.get(key) != val:
            raise ValueError('wrong build setting: ' + key)
    if not mods or 'golang.org/x/crypto' not in mods:
        raise ValueError('missing runtime module inventory')
    if mods.get('golang.org/x/crypto') != 'v0.60.0' or (scope == 'full' and mods.get('golang.org/x/net') != 'v0.64.0'):
        raise ValueError('unexpected linked rclone security module version')
    if scope == 'full' and not OTEL.issubset(mods):
        raise ValueError('missing expected full-build OTel modules')
    for name in OTEL.intersection(mods):
        if mods[name] != 'v1.47.0':
            raise ValueError('unexpected OTel version: ' + name)
    return {name: mods.get(name, 'not linked') for name in sorted(OTEL)}


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='command', required=True)
    g = sub.add_parser('graph'); g.add_argument('input'); g.add_argument('output')
    b = sub.add_parser('buildinfo'); b.add_argument('input'); b.add_argument('scope', choices=('full',))
    a = p.parse_args()
    try:
        content = pathlib.Path(a.input).read_text()
        if a.command == 'graph':
            hits, parents = legacy_imports(content)
            pathlib.Path(a.output).write_text('\n'.join(['legacy_package_count='+str(len(hits)), *hits, *[f'{x} -> {y}' for x,y in parents]])+'\n')
            return 3 if hits else 0
        for name, version in buildinfo(content, a.scope).items():
            print(f'{name}={version}')
        return 0
    except (OSError, ValueError) as e:
        print(f'BLOCKED: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
