"""Generate a strictly scoped experimental Dockerfile, never change originals."""
import sys
from pathlib import Path

SHARED = """COPY --from=crypto_bundle shared/ /opt/xtrapec-backport/
ENV PATH="/opt/xtrapec-backport/bin:${PATH}" LD_LIBRARY_PATH="/opt/xtrapec-backport/lib" SSL_CERT_FILE="/etc/ssl/certs/ca-certificates.crt" SSL_CERT_DIR="/etc/ssl/certs" OPENSSL_MODULES="/opt/xtrapec-backport/lib/ossl-modules"
"""
WHEEL="/tmp/crypto-wheels/cryptography-50.0.2-*.whl"
MOUNT="RUN --mount=type=bind,from=crypto_bundle,source=wheelhouse,target=/tmp/crypto-wheels,ro "
INSTALL="RUN python -m pip install --only-binary=:all: --upgrade pip==26.3 setuptools==84.2.1"
PIP="&& python -m pip install --only-binary=:all: "

def once(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Expected exactly one occurrence of {old!r}")
    return source.replace(old,new,1)

def transform(source, component, packaging="overlay", qualification="original"):
    if qualification not in ("original","combined","combined-local") or (qualification!="original" and (component!="gateway" or packaging!="apk")):
        raise ValueError("unsupported combined qualification mode")
    if packaging not in ("overlay","apk"):
        raise ValueError("unsupported packaging mode")
    if component in ("api","gateway"):
        if component=="api":
            # Preserve the existing psycopg wheel mount and all locked inputs.
            marker="RUN --mount=type=bind,from=psycopg_build,source=/wheelhouse,target=/tmp/psycopg-wheelhouse,readonly "
            source=once(source,marker,MOUNT+marker.removeprefix("RUN "))
            wheel_prefix="/tmp/psycopg-wheelhouse/psycopg_c-3.3.2-*.whl"
        else:
            source=once(source,INSTALL,MOUNT+INSTALL.removeprefix("RUN "))
            wheel_prefix="/tmp/wheelhouse/google_crc32c-1.9.0-*.whl"
        source=once(source,PIP+wheel_prefix,PIP+WHEEL+" "+wheel_prefix)
        marker="USER 10001:10001\n\n# Test-only"
    elif component=="web":
        marker="USER nginx\n"
    elif component=="postgres":
        marker="USER postgres\n"
    else:
        raise ValueError("Unsupported component")
    if packaging=="apk":
        packages=["libcrypto3","libssl3"]
        if component in ("api","gateway"):
            packages.append("openssl")
        install="RUN --network=none --mount=type=bind,from=crypto_bundle,source=apk,target=/tmp/crypto-apk,readonly "
        install+="apk --no-network --keys-dir /tmp/crypto-apk/keys --no-cache add --upgrade "+" ".join("/tmp/crypto-apk/packages/"+p+"-3.5.9-r9000.apk" for p in packages)
        install+="".join(" && apk info -v | grep -Fx '"+p+"-3.5.9-r9000'" for p in packages)
        install+=" && test ! -e /opt/xtrapec-backport\n"
        source=once(source,marker,install+marker)
        if qualification!="original":
            source=combined_gateway(source, qualification)
        return source
    return once(source,marker,SHARED+marker)


def combined_gateway(source, qualification="combined"):
    import json
    from pathlib import Path
    lock_name={"combined":"combined-lock.json","combined-local":"local-combined-lock.json"}[qualification]
    lock=json.loads(Path(__file__).with_name(lock_name).read_text())["artifacts"]["grpc"]
    official="grpcio-1.85.4-cp313-cp313-musllinux_1_2_x86_64.whl"
    source=once(source,MOUNT,MOUNT+"--mount=type=bind,from=crypto_bundle,source=grpc,target=/tmp/grpc-source,ro ")
    download=(
        "    && python -m pip download --only-binary=:all: --no-deps --dest /tmp/wheelhouse grpcio==1.85.4 \\\n"
        "    && printf '%s  %s\\n' f8465854ab700b4f85ab2abe9a18337b3b85bbbeced019567a0d963eaab94aee "+official+" | sha256sum -c - \\\n"
    )
    source=once(source,download,"    && (cd /tmp/grpc-source && printf '%s  %s\\n' "+lock["wheel_sha256"]+" "+lock["wheel"]+" | sha256sum -c -) \\\n")
    source=once(source,"/tmp/wheelhouse/"+official,"/tmp/grpc-source/"+lock["wheel"])
    return once(source,"26b89830f5462c5eee2f138ef027fd7e3f8b9f7f647499974e1ff67774de21cd",lock["native_sha256"])

if __name__=="__main__":
    component,src,dst,*mode=sys.argv[1:]
    Path(dst).write_text(transform(Path(src).read_text(),component,*mode))
