#!/usr/bin/env python3
"""Read-only offline planner. The manifest must come from the official release."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app.services.upgrade_path import plan
p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('--from-version',required=True);p.add_argument('--schema',required=True);p.add_argument('--postgres-major',type=int,required=True);p.add_argument('--arch',choices=['amd64','arm64'],required=True);p.add_argument('--target',required=True);p.add_argument('--namespace',required=True);p.add_argument('--api-digest',required=True);p.add_argument('--web-digest',required=True)
a=p.parse_args()
try:
    if a.manifest.stat().st_size>262144:raise ValueError('oversized manifest')
    m=json.loads(a.manifest.read_text());r=plan(m,a.from_version,a.target,a.arch,a.namespace,{'api':a.api_digest,'web':a.web_digest},a.schema,a.postgres_major)
    for s in r['steps']:
        d=s['digests'];s['references']={'XTRAPEC_API_IMAGE':a.namespace+'/xtrapec-api@'+d['api'],'XTRAPEC_WEB_IMAGE':a.namespace+'/xtrapec-web@'+d['web'],'XTRAPEC_POSTGRES_IMAGE':'postgres@'+d['postgres']}
    print(json.dumps(r,indent=2));sys.exit(0 if r['state'] in ('direct','checkpoint') else 3)
except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
    print('BLOCKED: invalid compatibility metadata',file=sys.stderr);sys.exit(2)
