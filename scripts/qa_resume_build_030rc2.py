#!/usr/bin/env python3
"""RC2 QA revision 1: verify known failed build evidence; no Docker mutation.
Re-zip is accepted only when every expected member has identical bytes.
"""
import hashlib,json,re,sys,zipfile
from pathlib import Path

EXPECTED = {'qa-rc2-Hh9PL3md/build/base-digests.txt': (500, '6ffdddd90e9163574d75296457c7d250ea8d433a3e267d346733255631fac90c'), 'qa-rc2-Hh9PL3md/build/build.log': (2845, 'b6c3539d42cc2244c1856af389c178d178a7e789e6dfea5a3af30c450bbd65ce'), 'qa-rc2-Hh9PL3md/build/gosu-status.txt': (187, '80bc09c59f75480f3df3a37c52719e4c500cf633c32658676b12bbc6eb000374'), 'qa-rc2-Hh9PL3md/build/gosu-upstream-version.txt': (35, '3efcf86334b669825d680c59a1d09d3933da0746e8c4ad944df8cf6bb40881b0'), 'qa-rc2-Hh9PL3md/build/postgres-base-reference.txt': (81, 'cad23aea7347b12fd5106fe559183eedd7dd30a19beb6779375b5e656e936f91'), 'qa-rc2-Hh9PL3md/build/postgres-config-diff.json': (93, 'aecac75db3519523fda88dd0cab37cd028660f8ea5fe32796e09d62efdbf6306'), 'qa-rc2-Hh9PL3md/build/postgres-final-config-diff.json': (93, 'aecac75db3519523fda88dd0cab37cd028660f8ea5fe32796e09d62efdbf6306'), 'qa-rc2-Hh9PL3md/build/postgres-inventory.txt': (1071, '9ecc3c7ce35032e843396f293e84387baeb33f5a7f0295778f28e98ada52e8a3'), 'qa-rc2-Hh9PL3md/build/postgres-libxml2-check.txt': (0, 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'), 'qa-rc2-Hh9PL3md/build.log': (2845, 'b6c3539d42cc2244c1856af389c178d178a7e789e6dfea5a3af30c450bbd65ce'), 'qa-rc2-Hh9PL3md/disk-before.txt': (89, 'c7e50b3d4a8b0dd8fd4bdaac003fce831681c3312442ec4559559a27ae72ea98'), 'qa-rc2-Hh9PL3md/host-memory-before.txt': (207, 'de14fbdd320f3289f1985bc7a44f324b69e4e0085b732a2f0c8c9d235f771ec4'), 'qa-rc2-Hh9PL3md/source-checksums.txt': (26776, '6e8f19f32801422a2cfe105a478e8dcc8d8260fe831b1a79d1a6e1c5a603a350'), 'qa-rc2-Hh9PL3md/source-manifest.sha256': (65, '1cda51bd461db89702b9d2a904e3a859c620342edfd7b681ee5202949e51faa7'), 'qa-rc2-Hh9PL3md/status.txt': (27, '75657d09a523307637a4a9c74f548d6b5765f4afbfd605ee2c7bcd7fb529616a')}
PREFIX = "qa-rc2-Hh9PL3md/"
ORIGINAL_SHA = "8aff52a6cc63a730af49d63d3215e21dc5646e0b0598d96b82fe629dd3cf13f4"
PG_SHORT_ID = "25ade9baf801"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_members(z, expected):
    # Exact members, no duplicates, no extraction from untrusted paths.
    entries=z.infolist()
    if len(entries)!=len(expected) or {i.filename for i in entries}!=set(expected):
        raise ValueError("Unexpected or duplicate archive members / Membri ZIP inattesi o duplicati")
    result={}
    for i in entries:
        size,h=expected[i.filename]
        if i.file_size!=size:
            raise ValueError("Unexpected member size / Dimensione inattesa: "+i.filename)
        with z.open(i) as f:
            data=f.read(size+1)
        if len(data)!=size or digest(data)!=h:
            raise ValueError("Evidence content mismatch / Evidenza differente: "+i.filename)
        result[i.filename]=data
    return result


def installed_libxml(inventory):
    # The no-argument installed listing is already collected offline by the runner.
    candidates=[s for s in inventory.splitlines() if s.startswith('libxml2-') and re.match(r'^libxml2-[0-9]',s)]
    if len(candidates)!=1 or not re.fullmatch(r'libxml2-[0-9][0-9A-Za-z._+~-]*-r[0-9]+',candidates[0]):
        raise ValueError("Missing/ambiguous installed libxml2 / libxml2 installata assente o ambigua")
    return candidates[0][len('libxml2-'):]


def prepare(path, target):
    raw=path.read_bytes() if path.stat().st_size<=1048576 else None
    if raw is None:
        raise ValueError("Unexpected evidence size / Dimensione evidenza inattesa")
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(raw)) as z:
        entries=verify_members(z,EXPECTED)
    # Write only known files into the new private QA directory.
    target.mkdir(mode=0o700,exist_ok=False)
    for name in ('base-digests.txt','postgres-base-reference.txt','postgres-config-diff.json','postgres-final-config-diff.json','postgres-inventory.txt'):
        (target/name).write_bytes(entries[PREFIX+'build/'+name])
    (target/'original-evidence.zip').write_bytes(raw)
    (target/'provenance.json').write_text(json.dumps({'original_archive_sha256':ORIGINAL_SHA,'supplied_archive_sha256':digest(raw),'all_member_bytes_match':True,'original_pg_short_id':PG_SHORT_ID},indent=2)+'\n')
    print('Original evidence verified / Evidenza originale verificata (all members)')


if __name__=='__main__':
    try:
        if len(sys.argv)==4 and sys.argv[1]=='prepare':
            prepare(Path(sys.argv[2]),Path(sys.argv[3]))
        elif len(sys.argv)==3 and sys.argv[1]=='version':
            print(installed_libxml(Path(sys.argv[2]).read_text()))
        else:
            raise ValueError('Usage / Uso: prepare ZIP DIR | version INVENTORY')
    except (OSError,ValueError,zipfile.BadZipFile,RuntimeError) as e:
        print('BLOCKED / BLOCCATO: '+str(e),file=sys.stderr)
        sys.exit(2)
