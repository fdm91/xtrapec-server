"""Opt-in native WebAuthn origin bound to an explicit APK signing certificate.

Never derive the trusted origin from a request header, client body or DAL fetch.
The Android origin identifies a signing key, not an independently attested package.
"""
import base64
import re
from app.config import get_settings

PACKAGES = {'it.xtrapec.android', 'it.xtrapec.android.test'}
DNS_NAME = re.compile(r'(?=.{1,253}\Z)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?')
FINGERPRINT = re.compile(r'(?:[0-9a-fA-F]{64}|(?:[0-9a-fA-F]{2}:){31}[0-9a-fA-F]{2})')


def association(rp_id: str, origin: str):
    cfg = get_settings()
    package, raw = cfg.android_passkey_package, cfg.android_passkey_cert_sha256
    # Native Credential Manager/DAL contract: exact DNS RP, canonical HTTPS
    # origin and default port. Browser-only subdomain/port rules are unchanged.
    if (not cfg.cookie_secure or package not in PACKAGES
            or not FINGERPRINT.fullmatch(raw) or not DNS_NAME.fullmatch(rp_id)
            or origin != 'https://' + rp_id):
        return None
    cert = bytes.fromhex(raw.replace(':', ''))
    if not any(cert):
        return None
    return {'rp_id': rp_id, 'package': package,
            'fingerprint': ':'.join(f'{b:02X}' for b in cert),
            'origin': 'android:apk-key-hash:' + base64.urlsafe_b64encode(cert).decode().rstrip('=')}


def expected_origins(rp_id: str, origin: str):
    mobile = association(rp_id, origin)
    return [origin, mobile['origin']] if mobile else origin
