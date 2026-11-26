#!/usr/bin/env python3
"""Correlate the exact Docker image, exported config and Trivy report.
No raw config/Env persisted; records field names and hashes only.
"""
import hashlib,json,subprocess,sys,tarfile
from pathlib import Path

FIELDS={'User':'','Entrypoint':[], 'Cmd':[], 'Env':[], 'WorkingDir':'', 'Volumes':{}, 'ExposedPorts':{}, 'Labels':{}, 'StopSignal':'', 'Healthcheck':{}, 'Shell':[], 'OnBuild':[], 'ArgsEscaped':False, 'Tty':False, 'OpenStdin':False, 'StdinOnce':False, 'NetworkDisabled':False, 'AttachStdin':False, 'AttachStdout':False, 'AttachStderr':False, 'Hostname':'', 'Domainname':''}


def compare_config(a,b):
    changed=[]
    for field,empty in FIELDS.items():
        av=a.get(field);bv=b.get(field)
        if (empty if av is None else av)!=(empty if bv is None else bv):changed.append(field)
    return changed


def correlate(inspect,archive_config,raw_hash,scan):
    meta=scan['Metadata'];report_config=meta['ImageConfig']
    layers=inspect['RootFS']['Layers']
    changes=compare_config(inspect['Config'],archive_config.get('config') or {})
    report_changes=compare_config(archive_config.get('config') or {},report_config.get('config') or {})
    platform=inspect.get('Architecture')==archive_config.get('architecture')==report_config.get('architecture') and inspect.get('Os')==archive_config.get('os')==report_config.get('os')
    layer_match=bool(layers) and layers==archive_config['rootfs']['diff_ids']==meta['DiffIDs']==report_config['rootfs']['diff_ids']
    hash_match=raw_hash==meta['ImageID']
    return {'docker_image_id':inspect['Id'],'archive_config_sha256':raw_hash,'trivy_image_id':meta['ImageID'],
            'docker_id_equals_export_hash':inspect['Id']==raw_hash,'ordered_diff_ids_match':layer_match,'diff_ids':layers,
            'platform_matches':platform,'runtime_changed_fields':changes,'report_changed_fields':report_changes,
            'archive_hash_matches_trivy':hash_match,'pass':layer_match and platform and hash_match and not changes and not report_changes}


def main():
    image,tarpath,report=sys.argv[1:]
    inspect=json.loads(subprocess.check_output(['docker','image','inspect',image],timeout=15))[0]
    if inspect['Id']!=image:raise ValueError('Unexpected Docker image')
    with tarfile.open(tarpath,'r:*') as tar:
        member=tar.getmember('manifest.json')
        if not member.isfile() or member.size>1048576:raise ValueError('Invalid archive manifest')
        manifest=json.load(tar.extractfile(member))
        if len(manifest)!=1:raise ValueError('Expected a single image')
        member=tar.getmember(manifest[0]['Config'])
        if not member.isfile() or member.size>2097152:raise ValueError('Invalid image configuration')
        raw=tar.extractfile(member).read()
    result=correlate(inspect,json.loads(raw),'sha256:'+hashlib.sha256(raw).hexdigest(),json.loads(Path(report).read_text()))
    print(json.dumps(result,indent=2));return 0 if result['pass'] else 1

if __name__=='__main__':sys.exit(main())
