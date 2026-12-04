"""Validate exact same-run intermediate bundle before any use."""
import hashlib
import os
import re
import sys
import tarfile
from pathlib import Path, PurePosixPath

def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def unpack(archive,dest,kind,origin="same-run"):
    archive,dest=Path(archive),Path(dest)
    expected=(archive/"bundle.tgz.sha256").read_text().split()
    if len(expected)!=2 or expected[1]!="bundle.tgz" or sha(archive/"bundle.tgz")!=expected[0]:
        raise ValueError("archive checksum mismatch")
    if origin == "qualified-46287657982":
        import json
        lock=json.loads(Path(__file__).with_name("combined-lock.json").read_text())
        key={"apk":"apk","4.0":"cryptography"}[kind]
        if expected[0]!=lock["artifacts"][key]["bundle_sha256"]:
            raise ValueError("wrong qualified bundle hash")
    elif origin == "qualified-local":
        import json
        if os.environ.get("XTRAPEC_LOCAL_LAB") != "1" or os.environ.get("RUNNER_ENVIRONMENT") != "local-private" or os.environ.get("GITHUB_ACTIONS") == "true":
            raise ValueError("local origin requires private local guard")
        lock=json.loads(Path(__file__).with_name("local-combined-lock.json").read_text())
        key={"apk":"apk","4.0":"cryptography"}[kind]
        if lock.get("executor") != "local-private" or expected[0]!=lock["artifacts"][key]["bundle_sha256"]:
            raise ValueError("wrong pinned local bundle hash")
    elif origin == "qualified-46426604095":
        if kind != "3.5" or expected[0] != "133d630c1258533e695248e342ff0e879855278212215ec152b04ba79a57d3c4":
            raise ValueError("wrong qualified 3.5 bundle")
    elif origin != "same-run":
        raise ValueError("unknown bundle origin")
    dest.mkdir()
    with tarfile.open(archive/"bundle.tgz","r:gz") as t:
        names=set()
        for m in t.getmembers():
            p=PurePosixPath(m.name)
            if p.is_absolute() or ".." in p.parts or not(m.isfile() or m.isdir()) or p in names:
                raise ValueError("unsafe or duplicate archive member")
            names.add(p)
        t.extractall(dest,filter="data")
    files={p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
    seen=set()
    for line in (dest/"SHA256SUMS").read_text().splitlines():
        digest,name=line.split("  ",1); p=PurePosixPath(name); n=p.as_posix()
        if p.is_absolute() or ".." in p.parts or n not in files or n in seen or not re.fullmatch(r"[a-f0-9]{64}",digest) or sha(dest/n)!=digest:
            raise ValueError("bundle file mismatch: "+n)
        seen.add(n)
    if seen!=files-{"SHA256SUMS"}: raise ValueError("manifest coverage mismatch")
    expected={"commit":os.environ["GITHUB_SHA"],"run":os.environ["GITHUB_RUN_ID"],
              "attempt":os.environ["GITHUB_RUN_ATTEMPT"],"public_release":"BLOCKED"}
    if origin in ("qualified-46287657982", "qualified-local"):
        item=lock["artifacts"][key]
        expected.update(commit=item["commit"],run=str(item["run"]),attempt=str(item["attempt"]))
    elif origin == "qualified-46426604095":
        expected.update(commit="c5e26522a3a7ecaef01853933e212bf472f18655",run="46426604095",attempt="1")
    expected.update({"kind":"apk"} if kind=="apk" else {"series":kind})
    actual=dict(line.split("=",1) for line in (dest/"identity.txt").read_text().splitlines())
    if actual!=expected: raise ValueError("wrong run or commit")
    marker="PASS_PRIVATE_APK_EXPERIMENT_ONLY" if kind=="apk" else "PASS_CUMULATIVE_SOURCE_EXPERIMENT_ONLY"
    if marker not in (dest/"evidence/result.txt").read_text().splitlines(): raise ValueError("qualification absent")
    print("PASS: bundle",kind,len(seen))

if __name__=="__main__": unpack(*sys.argv[1:])
