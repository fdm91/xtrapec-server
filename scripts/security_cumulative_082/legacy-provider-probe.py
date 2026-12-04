"""Private compatibility check only: never use RC4 for new data or TLS."""
import warnings

warnings.filterwarnings("error", message=r"OpenSSL 3's legacy provider failed to load.*")
from pathlib import Path
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.decrepit.ciphers.algorithms import ARC4
from cryptography.hazmat.primitives.ciphers import Cipher

# RFC 6229 section 2, 40-bit key, offset 0. Public synthetic test vector.
# Only a provider availability test: no application or security policy change.
key = bytes.fromhex("0102030405")
ciphertext = bytes.fromhex("b2396305f03dc027ccc3524a0a1118a8")
try:
    decryptor = Cipher(ARC4(key), mode=None).decryptor()
    actual = decryptor.update(ciphertext) + decryptor.finalize()
except UnsupportedAlgorithm:
    raise SystemExit("FAIL: legacy cipher unavailable")
if actual != bytes(16):
    raise SystemExit("FAIL: legacy cipher test vector mismatch")
maps = Path("/proc/self/maps").read_text()
if any(line.rstrip().endswith("/legacy.so") for line in maps.splitlines()):
    raise SystemExit("FAIL: dynamic legacy provider loaded")
print("PASS: built-in legacy provider compatibility; synthetic vector only")
