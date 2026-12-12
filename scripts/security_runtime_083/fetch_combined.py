"""Download exact private QA inputs; never accept an unpinned artifact or fallback build."""
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

LOCK=Path(__file__).with_name("combined-lock.json")
API="https://api.github.com/repos/fdm91github/xtrapec"

def require(ok,message):
    if not ok:
        raise ValueError(message)

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def members(z):
    result={}
    for info in z.infolist():
        p=PurePosixPath(info.filename)
        require(not info.is_dir() and len(p.parts)==1 and p.name==info.filename and "\\" not in info.filename and p.name not in (".","..") and not p.is_absolute(), "unexpected ZIP path")
        require(not stat.S_ISLNK(info.external_attr>>16) and info.filename not in result,"unsafe or duplicate ZIP member")
        result[info.filename]=info
    return result

def zip_sha(z,name):
    with z.open(name) as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def check_backport_report(report,spec,source):
    b=spec["backport"]
    require(report["scope"]=="PRIVATE_BORINGSSL_BACKPORT_QUALIFICATION_ONLY" and report["public_release"]=="BLOCKED","wrong backport scope")
    for field,key in (("advisory","advisory"),("upstream_fix_commit","upstream_fix_commit"),("backport_lock_sha256","lock_sha256"),("patched_sdist_sha256","patched_sdist_sha256"),("changed_members","changed_members"),("changed_sha256","changed_sha256")):
        require(report[field]==b[key],"backport evidence mismatch: "+field)
    require(report["base_commit"]==spec["boringssl_commit"] and report["original_manifest_sha256"]==spec["source_manifest_sha256"] and report["original_sdist_sha256"]==source["sdist_sha256"],"wrong backport base")
    require(b["advisory"]=="CVE-2026-35189" and len(b["changed_members"])==len(b["changed_sha256"])==6,"wrong backport coverage")
    for path,delta in b["changed_sha256"].items():
        require(source["file_sha256"][path]==delta["before"] and delta["before"]!=delta["after"],"wrong pre/post source identity")

def verify_backport(z,spec,source):
    b=spec["backport"]
    for name,key in (("grpc-backport-lock.json","lock_sha256"),("boringssl-backport.json","report_sha256"),("boringssl-native-backport.txt","native_report_sha256")):
        require(zip_sha(z,name)==b[key],"pinned backport evidence mismatch: "+name)
    check_backport_report(json.loads(z.read("boringssl-backport.json")),spec,source)
    require(z.read("patched-sdist.sha256").decode().split()==[b["patched_sdist_sha256"],"grpcio-1.85.4.tar.gz"],"patched source archive identity")
    symbols=z.read("boringssl-native-backport.txt").decode()
    require("bssl::x509v3_cache_extensions" in symbols and "DIST_POINT_set_dpname" not in symbols and "CVE-2026-35189 native symbol absent; X509 positive control present" in symbols,"missing backport native proof")

def verify_zip(path,spec):
    require(path.stat().st_size==spec["size"] and sha(path)==spec["sha256"],"artifact size/hash mismatch")
    with zipfile.ZipFile(path) as z:
        names=members(z)
        require(z.testzip() is None,"artifact CRC")
        if "bundle_sha256" in spec:
            require(set(names)=={"bundle.tgz","bundle.tgz.sha256"},"unexpected bundle members")
            require(z.read("bundle.tgz.sha256").decode().split()==[spec["bundle_sha256"],"bundle.tgz"] and zip_sha(z,"bundle.tgz")==spec["bundle_sha256"],"bundle hash mismatch")
        else:
            seen=set()
            for line in z.read("EVIDENCE_SHA256SUMS").decode().splitlines():
                h,n=line.split("  ",1)
                n=n.removeprefix("./")
                require(n in names and n not in seen and re.fullmatch("[0-9a-f]{64}",h) and zip_sha(z,n)==h,"gRPC evidence hash mismatch")
                seen.add(n)
            require(seen==set(names)-{"EVIDENCE_SHA256SUMS"},"gRPC evidence coverage")
            ident=dict(line.split("=",1) for line in z.read("identity.txt").decode().splitlines())
            require(ident=={"commit":spec["commit"],"run":str(spec["run"]),"attempt":str(spec["attempt"]),"component":"grpc-source","public_release":"BLOCKED"},"gRPC artifact identity")
            require(set(z.read("result.txt").decode().splitlines())=={"qualification=PASS_GRPC_SOURCE_BACKPORT_TLS_LAB_ONLY","application_base=2b26b69f3796271cc8b741b7755510127531a5b8","public_release=BLOCKED"},"missing exact backport qualification")
            for n,key in (("boringssl-source.json","source_manifest_sha256"),("toolchain.txt","toolchain_sha256"),("python-build-deps.txt","python_build_deps_sha256")):
                require(zip_sha(z,n)==spec[key],"gRPC pinned provenance mismatch")
            source=json.loads(z.read("boringssl-source.json"))
            for k in ("grpc_commit","boringssl_commit","verified_file_count","declared_source_count"):
                require(source[k]==spec[k],"gRPC source identity mismatch")
            require(len(source["file_sha256"])==spec["verified_file_count"],"source manifest coverage")
            verify_backport(z,spec,source)
            require(z.read("wheel.sha256").decode().split()==[spec["wheel_sha256"],spec["wheel"]] and zip_sha(z,spec["wheel"])==spec["wheel_sha256"],"wrong wheel")
            require(z.read("native.sha256").decode().strip()==spec["native_sha256"],"wrong native hash")
            tls=json.loads(z.read("grpc-tls.json"))
            require(tls["tls"]=="PASS" and tls["wrong_ca"]=="rejected" and tls["wrong_hostname"]=="rejected" and tls["mapped_sha256"][tls["native"]]==spec["native_sha256"],"gRPC TLS lab evidence")
            require(re.search(r"\b18 passed\b",z.read("gateway-regression.log").decode()),"gRPC regressions missing")

def get(path,token):
    req=urllib.request.Request(API+path,headers={"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"XtraPEC-private-native-qualification"})
    # Authorization must not follow the redirect to signed object storage.
    req.add_unredirected_header("Authorization","Bearer "+token)
    return urllib.request.urlopen(req,timeout=180)

def download(spec,path,token):
    with get("/actions/runs/"+str(spec["run"]),token) as r:
        run=json.load(r)
    require(run["head_sha"]==spec["commit"] and run["run_attempt"]==spec["attempt"] and run["status"]=="completed" and run["conclusion"]=="success" and run["head_repository"]["id"]==1473774976,"input run not qualified")
    with get("/actions/artifacts/"+str(spec["id"]),token) as r:
        artifact=json.load(r)
    require(artifact["id"]==spec["id"] and artifact["size_in_bytes"]==spec["size"] and artifact["digest"]=="sha256:"+spec["sha256"] and not artifact["expired"] and artifact["workflow_run"]["id"]==spec["run"],"artifact metadata mismatch")
    if "backport" in spec:
        require(run["repository"]["id"]==1473774976 and run["head_branch"]=="release-embedded-crypto-083","wrong backport repository or branch")
        require(artifact["name"]==f'embedded-crypto-grpc-source-{spec["commit"]}-{spec["run"]}-{spec["attempt"]}',"wrong backport artifact name")
    with get("/actions/artifacts/"+str(spec["id"])+"/zip",token) as r, path.open("xb") as f:
        require(r.geturl().startswith("https://"),"non-HTTPS artifact")
        remaining=spec["size"]
        while chunk:=r.read(1024*1024):
            remaining-=len(chunk)
            require(remaining>=0,"artifact exceeds pinned size")
            f.write(chunk)
        require(remaining==0,"artifact truncated")
    verify_zip(path,spec)

def main(component,temp):
    require(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("GITHUB_REPOSITORY")=="fdm91github/xtrapec" and os.environ.get("GITHUB_REF")=="refs/heads/release-openssl-runtime-083","private lab only")
    require(component in ("api","gateway","web","postgres"),"unknown component")
    lock=json.loads(LOCK.read_text())
    token=os.environ["QA_ARTIFACT_TOKEN"]
    temp=Path(temp)
    selected={"apk":"runtime-apk-bundle","cryptography":"runtime-crypto-40"}
    if component=="gateway":
        selected["grpc"]="grpc-source-wheel"
    evidence={}
    for k,target in selected.items():
        spec=lock["artifacts"][k]
        path=temp/("locked-"+k+".zip")
        download(spec,path,token)
        dest=temp/target
        dest.mkdir()
        with zipfile.ZipFile(path) as z:
            if k!="grpc":
                for n in ("bundle.tgz","bundle.tgz.sha256"):
                    with z.open(n) as src,(dest/n).open("xb") as out:
                        shutil.copyfileobj(src,out)
            else:
                with z.open(spec["wheel"]) as src,(dest/spec["wheel"]).open("xb") as out:
                    shutil.copyfileobj(src,out)
                require(sha(dest/spec["wheel"])==spec["wheel_sha256"],"extracted wheel mismatch")
                with zipfile.ZipFile(dest/spec["wheel"]) as w:
                    candidates=[n for n in w.namelist() if n.startswith("grpc/_cython/cygrpc") and n.endswith(".so")]
                    require(len(candidates)==1 and zip_sha(w,candidates[0])==spec["native_sha256"],"wheel native mismatch")
                ev=temp/"grpc-source-evidence"
                ev.mkdir()
                for n in ("identity.txt","result.txt","wheel.sha256","native.sha256","boringssl-source.json","grpc-source-lock.json","grpc-backport-lock.json","boringssl-backport.json","boringssl-native-backport.txt","patched-sdist.sha256","toolchain.txt","python-build-deps.txt","grpc-tls.json","grpc-ca-rejection.txt","gateway-regression.log","cygrpc-elf.txt","EVIDENCE_SHA256SUMS"):
                    (ev/n).write_bytes(z.read(n))
        path.unlink()
        evidence[k]=spec
        print("PASS: exact qualified input",k,spec["id"],spec["sha256"])
    (temp/"combined-inputs.json").write_text(json.dumps({"component":component,"artifacts":evidence},indent=2)+"\n")

if __name__=="__main__":
    main(*sys.argv[1:])
