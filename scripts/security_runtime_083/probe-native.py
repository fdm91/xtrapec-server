"""Runtime-only tests; all TLS endpoints and data are synthetic and isolated."""
import hashlib
import importlib.util
import json
import os
import pathlib
import ssl
import time


def mapped_crypto():
    paths = set()
    for line in pathlib.Path("/proc/self/maps").read_text().splitlines():
        p = line.split(maxsplit=5)
        if len(p) == 6 and p[5].startswith("/") and any(s in p[5] for s in ("libssl", "libcrypto", "libpq", "cygrpc", "psycopg_", "_rust.abi3")):
            paths.add(p[5])
    result = {}
    for p in sorted(paths):
        with open(p, "rb") as f:
            result[p] = hashlib.file_digest(f, "sha256").hexdigest()
    return result


def postgres(impl):
    import psycopg
    from cryptography.hazmat.backends.openssl.backend import backend
    assert psycopg.__version__ == "3.3.2"
    assert psycopg.pq.__impl__ == impl
    assert os.getuid() == 10001
    assert importlib.util.find_spec("pip") is None
    if impl == "c":
        assert importlib.util.find_spec("psycopg_binary") is None
        assert psycopg.pq.__build_version__ == psycopg.pq.version() == 180007
    params = dict(host="pg-tls", dbname="xtrapec", user="xtrapec", password="ci-test-only",
                  sslmode="verify-full", sslrootcert="/tls/ca.crt", connect_timeout=5)
    with psycopg.connect(**params) as conn:
        tls = conn.execute("select ssl, version, cipher from pg_stat_ssl where pid=pg_backend_pid()").fetchone()
        assert tls[0] and tls[1] in ("TLSv1.2", "TLSv1.3")
        conn.execute("create temp table crypto_probe (v bytea)")
        payload = bytes(range(256))
        conn.execute("insert into crypto_probe values (%s)", (payload,))
        assert conn.execute("select v from crypto_probe").fetchone()[0] == payload
        start = time.monotonic()
        for i in range(250):
            assert conn.execute("select %s::int", (i,)).fetchone()[0] == i
        elapsed = time.monotonic() - start
        conn.rollback()
    for change, expected in [
        ({"sslrootcert": "/tls/wrong-ca.crt"}, ("certificate verify failed", "certificate verification failed", "certificate validation failed")),
        ({"host": "pg-wrong"}, ("does not match host name", "hostname mismatch", "does not match hostname")),
    ]:
        try:
            with psycopg.connect(**(params | change)):
                raise AssertionError("TLS negative control accepted")
        except psycopg.OperationalError as e:
            if not any(s in str(e).lower() for s in expected):
                raise AssertionError("negative control failed for unexpected reason") from e
    maps = mapped_crypto()
    if impl == "c":
        assert any(p.startswith("/usr/lib/libpq.so") for p in maps), maps
        assert not any("psycopg_binary" in p for p in maps), maps
        prefix=os.environ.get("LAB_OPENSSL_PREFIX","/opt/xtrapec-backport/lib/")
        assert prefix in ("/usr/lib/","/opt/xtrapec-backport/lib/")
        for lib,env in (("libssl.so.3","LAB_SSL_SHA256"),("libcrypto.so.3","LAB_CRYPTO_SHA256")):
            assert maps.get(prefix+lib)==os.environ[env],maps
        assert not any(("libssl" in p or "libcrypto" in p) and p not in (prefix+"libssl.so.3",prefix+"libcrypto.so.3") for p in maps),maps
        if prefix=="/usr/lib/":
            assert not os.environ.get("LD_LIBRARY_PATH")
            assert not pathlib.Path("/opt/xtrapec-backport").exists()
    else:
        assert any("psycopg_binary" in p and "libpq" in p for p in maps), maps
    print(json.dumps({"implementation": impl, "libpq": psycopg.pq.version(),
                      "build_libpq": psycopg.pq.__build_version__, "python_ssl": ssl.OPENSSL_VERSION,
                      "cryptography_ssl": backend.openssl_version_text(), "tls": tls,
                      "roundtrips": 250, "seconds": elapsed, "negative_controls": "PASS",
                      "mapped_sha256": maps}, indent=2))



if __name__ == "__main__":
    postgres("c")
