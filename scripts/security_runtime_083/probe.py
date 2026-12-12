"""Run in the actual final Python runtime without network or credentials."""
import hashlib
import importlib.util
import json
import os
import re
import ssl
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("error", message=r"OpenSSL 3's legacy provider failed to load.*")
import cryptography
from cryptography.hazmat.backends.openssl.backend import backend
from cryptography.hazmat.bindings import _rust
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def verify_rclone(path, expected):
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError("invalid expected rclone SHA256")
    with open(path, "rb") as binary:
        actual = hashlib.file_digest(binary, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"rclone SHA256 mismatch: expected {expected}, got {actual}")


mode,component,expected_native,expected_ssl,expected_crypto,*grpc_arg=sys.argv[1:]
expected_grpc=grpc_arg[0] if grpc_arg else "26b89830f5462c5eee2f138ef027fd7e3f8b9f7f647499974e1ff67774de21cd"
assert len(grpc_arg)<=1 and expected_grpc in ("26b89830f5462c5eee2f138ef027fd7e3f8b9f7f647499974e1ff67774de21cd","c931290a2d5ec17cc4e2d485ff1ab8f6a8211d1ffc87104b0594bef28efb39c1","6f1ae5881300d449102c2e0325f34f7f1a39b3412819a107ad10050c27fdf448")
assert os.getuid()==10001
assert cryptography.__version__ == ("51.0.0" if mode == "vendor" else "50.0.2")
if mode == "vendor":
    assert ssl.OPENSSL_VERSION.startswith("OpenSSL 3.5.10 ")
    assert backend.openssl_version_text().startswith("OpenSSL 4.1.1 ")
context=ssl.create_default_context()
assert context.cert_store_stats()["x509_ca"]>0
f=Fernet(Fernet.generate_key())
assert f.decrypt(f.encrypt(b"synthetic runtime probe"))==b"synthetic runtime probe"
a=AESGCM(AESGCM.generate_key(bit_length=256))
nonce=os.urandom(12)
assert a.decrypt(nonce,a.encrypt(nonce,b"test",None),None)==b"test"
if component=="api":
    import psycopg
    if mode == "vendor":
        import importlib.metadata
        assert importlib.metadata.version("pyOpenSSL") == "26.5.1"
    assert psycopg.__version__=="3.3.2" and psycopg.pq.__impl__=="c"
    assert psycopg.pq.__build_version__==psycopg.pq.version()==180007
    assert importlib.util.find_spec("psycopg_binary") is None
    # Historical callers retain their original pin; current candidate supplies its locked hash.
    expected_rclone = os.environ.get("LAB_RCLONE_SHA256", "b351a16b90585397af16ef5373b252d1c04c62078f112eaa22ffda2e8fcb82ad")
    verify_rclone(Path("/usr/local/bin/rclone"), expected_rclone)
    print("psycopg",psycopg.__version__,"libpq",psycopg.pq.version())
elif component=="gateway":
    import grpc
    import firebase_admin
    from grpc._cython import cygrpc
    assert grpc.__version__=="1.85.4"
    with open(cygrpc.__file__,"rb") as native_file:
        assert hashlib.file_digest(native_file,"sha256").hexdigest()==expected_grpc
    print("grpc",grpc.__version__,"firebase-admin imported; exact expected native hash matched")
else:
    raise ValueError(component)
paths=sorted({fields[5] for line in Path("/proc/self/maps").read_text().splitlines()
              if len(fields:=line.split(maxsplit=5))==6 and fields[5].startswith("/")
              and any(word in fields[5] for word in ("libssl","libcrypto","libpq","psycopg_","_rust","cygrpc"))})
def sha(p):
    with open(p,"rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
native=sha(_rust.__file__)
print(json.dumps({"mode":mode,"python_ssl":ssl.OPENSSL_VERSION,"cryptography_ssl":backend.openssl_version_text(),
                  "native_path":_rust.__file__,"native_sha256":native,"maps":paths,"mapped_sha256":{p:sha(p) for p in paths},
                  "trust":ssl.get_default_verify_paths()._asdict()},indent=2))
if mode in ("patched", "vendor"):
    prefix=os.environ.get("LAB_OPENSSL_PREFIX","/opt/xtrapec-backport/lib/")
    assert prefix in ("/usr/lib/","/opt/xtrapec-backport/lib/")
    if prefix=="/usr/lib/":
        assert not os.environ.get("LD_LIBRARY_PATH")
        assert not Path("/opt/xtrapec-backport").exists()
    assert native==expected_native,"wrong cryptography native extension"
    for lib,expected in (("libssl.so.3",expected_ssl),("libcrypto.so.3",expected_crypto)):
        path=prefix+lib
        assert path in paths and sha(path)==expected,"wrong loaded library: "+lib
    assert not any(("libssl" in p or "libcrypto" in p) and p not in (prefix+"libssl.so.3",prefix+"libcrypto.so.3") for p in paths),"unexpected second OpenSSL library"
    if component=="api":
        assert any(p.startswith("/usr/lib/libpq.so") for p in paths)
        assert not any("psycopg_binary" in p for p in paths)
    print("Other potentially embedded or separately linked libraries require independent review:",
          [p for p in paths if not p.startswith(prefix) and "cryptography" not in p])
print("PASS: synthetic runtime crypto and trust-store probe; not a security approval")
