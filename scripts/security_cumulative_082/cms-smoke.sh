#!/bin/sh
# Synthetic positive and negative CRL checks. No hostile input or real data.
set -eu
O=${1:?Absolute openssl executable required}
case "$O" in /*) ;; *) exit 2;; esac
test -x "$O"
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT HUP INT TERM
cd "$D"
umask 077
mkdir newcerts
: > index.txt
printf '1000\n' > serial
printf '1000\n' > crlnumber
cat > ca.cnf <<'CONF'
[ca]
default_ca = local_ca
[local_ca]
database = index.txt
new_certs_dir = newcerts
certificate = ca.pem
private_key = ca.key
serial = serial
crlnumber = crlnumber
default_md = sha256
default_days = 7
default_crl_days = 2
policy = subject_policy
x509_extensions = signer
[subject_policy]
commonName = supplied
[signer]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature
extendedKeyUsage = emailProtection
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
CONF
"$O" req -x509 -newkey rsa:2048 -nodes -days 7 -sha256 -subj '/CN=XtraPEC synthetic lab CA' -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' -keyout ca.key -out ca.pem >setup.log 2>&1
"$O" req -new -newkey rsa:2048 -nodes -sha256 -subj '/CN=Synthetic signer' -keyout signer.key -out signer.csr >>setup.log 2>&1
"$O" ca -batch -config ca.cnf -in signer.csr -out signer.pem >>setup.log 2>&1
printf 'XtraPEC synthetic CMS verification\n' > message.txt
"$O" cms -sign -binary -nodetach -in message.txt -signer signer.pem -inkey signer.key -outform DER -out message.der >>setup.log 2>&1
"$O" ca -gencrl -config ca.cnf -out valid.crl >>setup.log 2>&1
cat ca.pem valid.crl > trusted.pem
"$O" cms -verify -binary -inform DER -in message.der -CAfile trusted.pem -crl_check_all -out verified.txt >valid.log 2>&1
cmp message.txt verified.txt
if "$O" cms -verify -binary -inform DER -in message.der -CAfile ca.pem -crl_check_all -out missing.txt >missing.log 2>&1; then
  echo 'FAIL: missing CRL accepted' >&2; exit 1
fi
grep -qi 'unable to get certificate CRL' missing.log
"$O" ca -config ca.cnf -revoke signer.pem >>setup.log 2>&1
"$O" ca -gencrl -config ca.cnf -out revoked.crl >>setup.log 2>&1
cat ca.pem revoked.crl > revoked-trust.pem
if "$O" cms -verify -binary -inform DER -in message.der -CAfile revoked-trust.pem -crl_check_all -out revoked.txt >revoked.log 2>&1; then
  echo 'FAIL: revoked certificate accepted' >&2; exit 1
fi
grep -qi 'certificate revoked' revoked.log
printf 'PASS: signed content unchanged; missing CRL and revoked certificate rejected\n'
