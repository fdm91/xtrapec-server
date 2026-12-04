"""Repeat the qualified gRPC synthetic TLS controls on the combined runtime."""
import concurrent.futures
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import warnings

warnings.filterwarnings("error",message=r"OpenSSL 3's legacy provider failed to load.*")
import grpc
import firebase_admin
from grpc._cython import cygrpc
from cryptography.hazmat.bindings import _rust
from gateway.api import app

def sha(path):
    with open(path,"rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

assert grpc.__version__=="1.85.4"
assert os.getuid()==10001 and importlib.util.find_spec("pip") is None
native=sha(cygrpc.__file__)
expected=os.environ.get("LAB_GRPC_NATIVE_SHA256","c931290a2d5ec17cc4e2d485ff1ab8f6a8211d1ffc87104b0594bef28efb39c1")
assert expected in ("c931290a2d5ec17cc4e2d485ff1ab8f6a8211d1ffc87104b0594bef28efb39c1","6f1ae5881300d449102c2e0325f34f7f1a39b3412819a107ad10050c27fdf448") and native==expected
p=Path("/tls")
credentials=grpc.ssl_server_credentials([((p/"server.key").read_bytes(),(p/"server.crt").read_bytes())])
server=grpc.server(concurrent.futures.ThreadPoolExecutor(max_workers=2))
server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler("lab.Echo",{"Call":grpc.unary_unary_rpc_method_handler(lambda data,context:data)}),))
port=server.add_secure_port("127.0.0.1:0",credentials)
assert port>0
server.start()
try:
    for host,ca,expected in [("localhost","ca.crt",None),("localhost","wrong-ca.crt",("certificate","ssl handshake")),("127.0.0.1","ca.crt",("hostname verification check failed","peer name","hostname mismatch"))]:
        ok=expected is None
        with grpc.secure_channel(f"{host}:{port}",grpc.ssl_channel_credentials((p/ca).read_bytes())) as channel:
            try:
                result=channel.unary_unary("/lab.Echo/Call")(b"synthetic",timeout=8)
                assert ok and result==b"synthetic","unexpected TLS acceptance or response"
            except grpc.RpcError as e:
                if ok or e.code()!=grpc.StatusCode.UNAVAILABLE:
                    raise
                assert any(s in e.details().lower() for s in expected),e.details()
    paths={fields[5] for line in Path("/proc/self/maps").read_text().splitlines() if len(fields:=line.split(maxsplit=5))==6 and fields[5].startswith("/") and any(s in fields[5] for s in ("libssl","libcrypto","cygrpc","_rust.abi3"))}
    print(json.dumps({"grpc":grpc.__version__,"native":cygrpc.__file__,"native_sha256":native,"cryptography_native_sha256":sha(_rust.__file__),"tls":"PASS","wrong_ca":"rejected","wrong_hostname":"rejected","mapped_sha256":{p:sha(p) for p in sorted(paths)}},indent=2))
finally:
    server.stop(0).wait(5)
