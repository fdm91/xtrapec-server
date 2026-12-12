"""Strict explicit tested upgrade graph; no implicit version ranges or commands."""
import re
from collections import deque

VERSION_RE = re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(alpha|beta|rc)\.(0|[1-9]\d*))?$')
DIGEST = re.compile(r'^sha256:[0-9a-f]{64}$')
SCHEMA = re.compile(r'^[a-zA-Z0-9_]{1,32}$')


def version_key(tag):
    if not isinstance(tag,str) or len(tag)>80:return None
    m=VERSION_RE.fullmatch(tag)
    if not m:return None
    a,b,c,stage,n=m.groups()
    return int(a),int(b),int(c),{'alpha':0,'beta':1,'rc':2,None:3}[stage],int(n or 0)


def plan(manifest, installed, target, arch, namespace, digests, installed_schema, installed_postgres_major=17):
    """Manifest is release metadata from official GitHub over TLS, not executable input.
    No path is offered without explicit edges, matching target images and architecture.
    """
    if not isinstance(manifest,dict) or manifest.get('format')!=1 or manifest.get('target')!=target or manifest.get('namespace')!=namespace:
        raise ValueError('manifest identity')
    releases=manifest.get('releases');edges=manifest.get('tested_edges')
    if not isinstance(releases,dict) or len(releases)>256 or not isinstance(edges,list) or len(edges)>1024:
        raise ValueError('manifest bounds')
    if arch not in ('amd64','arm64') or version_key(installed) is None or version_key(target) is None:
        raise ValueError('invalid source or target')
    for v,r in releases.items():
        if version_key(v) is None or not isinstance(r,dict) or not isinstance(r.get('schema'),str) or not SCHEMA.fullmatch(r['schema']) or type(r.get('postgres_major')) is not int or not 17<=r['postgres_major']<=99:
            raise ValueError('invalid release record')
        images=r.get('images')
        if not isinstance(images,dict) or not images or set(images)-{'amd64','arm64'}:raise ValueError('platform metadata')
        for a,parts in images.items():
            if not isinstance(parts,dict) or set(parts)!={'api','web','postgres'} or not all(isinstance(x,str) and DIGEST.fullmatch(x) for x in parts.values()):raise ValueError('invalid image digest')
    t=releases.get(target,{}).get('images',{}).get(arch,{})
    if set(digests)!={'api','web'} or any(t.get(k)!=v for k,v in digests.items()):raise ValueError('published digests do not match manifest')
    graph={};seen=set()
    for e in edges:
        if not isinstance(e,dict) or set(e)!={'from','to','source_schema','source_postgres_major','architectures'}:raise ValueError('invalid edge')
        s,d=e['from'],e['to'];platforms=e['architectures']
        if version_key(s) is None or d not in releases or version_key(s)>=version_key(d) or not isinstance(e['source_schema'],str) or not SCHEMA.fullmatch(e['source_schema']):raise ValueError('invalid edge direction/schema')
        if not isinstance(platforms,list) or not platforms or any(a not in ('amd64','arm64') or a not in releases[d]['images'] for a in platforms) or len(set(platforms))!=len(platforms):raise ValueError('edge platforms')
        if type(e['source_postgres_major']) is not int or not 17<=e['source_postgres_major']<=99:raise ValueError('invalid source major')
        if (s,d) in seen or (s in releases and (releases[s]['schema']!=e['source_schema'] or releases[s]['postgres_major']!=e['source_postgres_major'])):raise ValueError('duplicate/incompatible edge')
        seen.add((s,d));graph.setdefault(s,[]).append(e)
    queue=deque([(installed,installed_schema,installed_postgres_major,[])])
    visited={installed}
    while queue:
        s,schema,major,steps=queue.popleft()
        for e in sorted(graph.get(s,[]),key=lambda x:version_key(x['to']),reverse=True):
            d=e['to'];r=releases[d]
            if arch not in e['architectures'] or e['source_schema']!=schema or e['source_postgres_major']!=major or version_key(d)>version_key(target) or d in visited:continue
            step={'version':d,'schema':r['schema'],'postgres_major':r['postgres_major'],'postgres_major_change':major!=r['postgres_major'],'digests':r['images'][arch],
                  'url':f'https://github.com/fdm91/xtrapec-server/releases/tag/v{d}'}
            path=steps+[step]
            if d==target:return {'state':'direct' if len(path)==1 else 'checkpoint','steps':path}
            visited.add(d);queue.append((d,r['schema'],r['postgres_major'],path))
    return {'state':'unsupported','steps':[]}
