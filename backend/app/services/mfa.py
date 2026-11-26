"""RFC 6238 TOTP with replay protection. Never log raw secret or OTP."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def generate_totp_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip('=')


def code_for_counter(secret: str, counter: int) -> str:
    key = base64.b32decode(secret.upper() + '=' * (-len(secret) % 8))
    mac = hmac.new(key, struct.pack('>Q', counter), hashlib.sha1).digest()
    offset = mac[-1] & 15
    value = struct.unpack('>I', mac[offset:offset + 4])[0] & 0x7fffffff
    return f'{value % 1000000:06d}'


def match_counter(secret: str, token: str, last_counter=None, timestamp=None):
    if len(token) != 6 or not token.isascii() or not token.isdecimal():
        return None
    current = int(time.time() if timestamp is None else timestamp) // 30
    for step in (0, -1, 1):
        counter = current + step
        if counter < 0 or (last_counter is not None and counter <= last_counter):
            continue
        if hmac.compare_digest(code_for_counter(secret, counter), token):
            return counter
    return None


def provisioning_uri(secret: str, email: str):
    return f'otpauth://totp/{quote("XtraPEC:" + email)}?secret={secret}&issuer=XtraPEC&algorithm=SHA1&digits=6&period=30'
