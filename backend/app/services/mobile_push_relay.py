"""Dormant Android relay protocol; native push is unavailable in Server 1.0.0.

Contract 2: the official Android app obtains a short-lived, per-device delivery
grant directly from the gateway after device attestation and proof of possession.
An installation never sees an FCM sender key or an FCM registration token.
This module cannot mint grants, select arbitrary destinations or send custom text.
No outgoing request is made without a grant or an authenticated status request.
"""
from datetime import datetime, timedelta, timezone
from enum import Enum
import json
import re
import threading
import time

import requests
from urllib3.exceptions import HTTPError as UrllibHTTPError

ORIGIN = None
CONTRACT = 2
MAX_GRANT_AGE = 7 * 86400
_GRANT = re.compile(r'[A-Za-z0-9_-]{43,128}', re.ASCII)
_BINDING = re.compile(r'[A-Za-z0-9_-]{32,128}', re.ASCII)


class Outcome(str, Enum):
    ACCEPTED = 'accepted'
    REVOKED = 'revoked'
    REJECTED = 'rejected'
    UNKNOWN = 'unknown'


class RelayUnavailable(Exception):
    pass


class InvalidGrant(Exception):
    pass


def valid_grant(grant, binding):
    return (isinstance(grant, str) and _GRANT.fullmatch(grant) is not None
            and isinstance(binding, str) and _BINDING.fullmatch(binding) is not None)


def enabled():
    """No runtime setting or central service in 1.0.0; tests use synthetic origins."""
    return ORIGIN is not None


def _request(operation, grant=None, binding=None):
    if not enabled():
        raise RelayUnavailable()
    if operation not in ('status', 'verify', 'deliver'):
        raise ValueError('Invalid relay operation')
    headers = {'Accept': 'application/json'}
    payload = None
    if operation != 'status':
        if not valid_grant(grant, binding):
            raise InvalidGrant()
        headers['Authorization'] = 'Bearer ' + grant
        payload = {'contract': CONTRACT, 'binding': binding}
    paths = {'status':'/v1/status', 'verify':'/v1/grants/verify', 'deliver':'/v1/deliver'}
    try:
        with requests.Session() as session:
            session.trust_env = False
            with session.request('GET' if operation == 'status' else 'POST',
                                 ORIGIN + paths[operation], json=payload, headers=headers,
                                 timeout=(2, 4), verify=True, allow_redirects=False, stream=True) as response:
                if response.status_code not in (200, 202, 410):
                    return response.status_code, {}
                # Bound decoded bytes and never log provider response bodies or credentials.
                raw = response.raw.read(2049, decode_content=True)
                if len(raw) > 2048:
                    raise RelayUnavailable()
                body = json.loads(raw)
                if not isinstance(body, dict):
                    raise RelayUnavailable()
                return response.status_code, body
    except (requests.RequestException, UrllibHTTPError, OSError, ValueError, TypeError, RecursionError):
        raise RelayUnavailable() from None


_status_lock = threading.Lock()
_status_until = 0.0
_status_value = False


def ready():
    """Only invoked by the authenticated contract-2 status endpoint.
    At most one concurrent probe; callers do not wait on another probe."""
    global _status_until, _status_value
    if not enabled():
        return False
    if time.monotonic() < _status_until:
        return _status_value
    if not _status_lock.acquire(blocking=False):
        return False
    try:
        if time.monotonic() < _status_until:
            return _status_value
        try:
            status, body = _request('status')
            _status_value = (status == 200 and set(body)=={'contract','ready'}
                             and type(body['contract']) is int and body['contract']==CONTRACT and body['ready'] is True)
        except RelayUnavailable:
            _status_value = False
        _status_until = time.monotonic() + (60 if _status_value else 15)
        return _status_value
    finally:
        _status_lock.release()


def verify_grant(grant, binding):
    """Gateway must validate exact grant/binding; expiry cannot exceed seven days."""
    status, body = _request('verify', grant, binding)
    if status in (401, 403, 404, 410, 422):
        raise InvalidGrant()
    if status != 200:
        raise RelayUnavailable()
    expiry = body.get('expires_at')
    if (set(body) != {'contract','valid','expires_at'} or body.get('contract') != CONTRACT
            or type(body.get('contract')) is not int or body.get('valid') is not True or type(expiry) is not int):
        raise InvalidGrant()
    current = datetime.now(timezone.utc)
    if not current.timestamp() + 30 < expiry <= current.timestamp() + MAX_GRANT_AGE:
        raise InvalidGrant()
    return datetime.fromtimestamp(expiry, timezone.utc)


def deliver(grant, binding):
    """Exactly one bounded attempt; acceptance is not device delivery."""
    try:
        status, body = _request('deliver', grant, binding)
    except (RelayUnavailable, InvalidGrant):
        return Outcome.UNKNOWN
    if (status == 202 and set(body)=={'contract','accepted'} and type(body['contract']) is int
            and body['contract']==CONTRACT and body['accepted'] is True):
        return Outcome.ACCEPTED
    if status == 410 and body == {'contract': CONTRACT, 'code': 'grant_revoked'}:
        return Outcome.REVOKED
    if status in (400, 401, 403, 404, 422):
        return Outcome.REJECTED
    return Outcome.UNKNOWN
