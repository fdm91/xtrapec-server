"""Optional installation-owned Android relay protocol (disabled by default).

Contract 2: the official Android app obtains a short-lived, per-device delivery
grant directly from the gateway after device attestation and proof of possession.
An installation never sees an FCM sender key or an FCM registration token.
This module cannot mint grants, select arbitrary destinations or send custom text.
No outgoing request is made without a grant or an authenticated status request.
"""
from datetime import datetime, timedelta, timezone
from enum import Enum
import json
import hashlib
import ipaddress
import socket
import ssl
from urllib.parse import urlsplit
from urllib3 import HTTPSConnectionPool, Timeout
from app.config import get_settings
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


def validated_origin(value):
    if not isinstance(value, str) or not value.isascii() or any(ord(c) <= 32 or ord(c) == 127 for c in value) or '\\' in value:
        raise ValueError('Invalid gateway origin')
    parsed = urlsplit(value)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment:
        raise ValueError('Invalid gateway origin')
    port = parsed.port if parsed.port is not None else 443
    host = parsed.hostname.lower()
    if not re.fullmatch(r'[a-z0-9.-]+|[a-f0-9:]+', host) or host.endswith('.') or not 1 <= port <= 65535:
        raise ValueError('Invalid gateway host')
    return 'https://' + ('[' + host + ']' if ':' in host else host) + (':' + str(port) if port != 443 else '')


from contextvars import ContextVar
from functools import wraps
from inspect import signature

_override = ContextVar('android_gateway', default=None)


def configured(fn):
    """Pin one database configuration through grant verification and delivery."""
    params = signature(fn)

    @wraps(fn)
    def wrapped(*args, **kwargs):
        from app.models import PlatformExtras
        from sqlalchemy import select
        db = params.bind(*args, **kwargs).arguments['db']
        value = db.scalar(select(PlatformExtras.android_gateway).where(PlatformExtras.id == 1))
        token = _override.set(value)
        try:
            return fn(*args, **kwargs)
        finally:
            _override.reset(token)
    return wrapped


def configuration():
    if ORIGIN is not None:  # In-process synthetic protocol tests only.
        return {'gateway_url': validated_origin(ORIGIN)}
    override = _override.get()
    if override is not None:
        return gateway_config(**override)
    cfg = get_settings()
    return gateway_config(cfg.mobile_push_gateway_enabled, cfg.mobile_push_gateway_url,
                          cfg.mobile_push_gateway_project, cfg.mobile_push_gateway_app_id,
                          cfg.mobile_push_gateway_client_api_key)


def gateway_config(enabled, gateway_url, project_id, app_id, client_api_key):
    if not enabled:
        return None
    try:
        origin = validated_origin(gateway_url)
    except ValueError:
        return None
    if not re.fullmatch(r'[a-z][a-z0-9-]{4,28}[a-z0-9]', project_id) or not re.fullmatch(r'1:[0-9]{5,24}:android:[a-f0-9]{8,64}', app_id):
        return None
    if not re.fullmatch(r'[A-Za-z0-9_-]{20,128}', client_api_key):
        return None
    return {'gateway_url': origin, 'provider': 'fcm', 'project_id': project_id,
            'app_id': app_id, 'client_api_key': client_api_key}


def identity():
    conf = configuration()
    return hashlib.sha256(json.dumps(conf, sort_keys=True).encode()).hexdigest() if conf else None


def live_identity(db):
    """Refresh after a gateway call that crossed a database transaction boundary."""
    from sqlalchemy import select
    from app.models import PlatformExtras
    value = db.scalar(select(PlatformExtras.android_gateway).where(PlatformExtras.id == 1))
    token = _override.set(value)
    try:
        return identity()
    finally:
        _override.reset(token)


def enabled():
    return configuration() is not None


def resolved_address(host, port):
    # The origin is trusted deployment configuration, never a request parameter.
    # Allow RFC1918/ULA for local deployments, reject special destinations and
    # bind the TLS connection to the exact resolved address (no second DNS lookup).
    addresses = {ipaddress.ip_address(row[4][0]) for row in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
    if not addresses:
        raise RelayUnavailable()
    for ip in addresses:
        ip = ip.ipv4_mapped if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped else ip
        private = any(ip in ipaddress.ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','fc00::/7') if ip.version == ipaddress.ip_network(net).version)
        if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved or not (ip.is_global or private):
            raise RelayUnavailable()
    return str(sorted(addresses, key=lambda x: (x.version, int(x)))[0])


def _pinned_request(origin, path, operation, payload, headers):
    parsed = urlsplit(origin)
    port = parsed.port or 443
    ip = resolved_address(parsed.hostname, port)
    pool = HTTPSConnectionPool(ip, port, server_hostname=parsed.hostname, assert_hostname=parsed.hostname,
                               ssl_context=ssl.create_default_context(), timeout=Timeout(connect=2, read=4), retries=False)
    response = None
    try:
        headers = {**headers, 'Host': parsed.netloc, 'Content-Type': 'application/json', 'Accept-Encoding': 'identity'}
        response = pool.urlopen('GET' if operation == 'status' else 'POST', path, headers=headers,
                                body=json.dumps(payload).encode() if payload is not None else None,
                                redirect=False, retries=False, preload_content=False)
        if response.status not in (200, 202, 410):
            return response.status, {}
        raw = response.read(2049, decode_content=False)
        if len(raw) > 2048:
            raise RelayUnavailable()
        body = json.loads(raw)
        if not isinstance(body, dict):
            raise RelayUnavailable()
        return response.status, body
    finally:
        if response is not None: response.close()
        pool.close()


def _request(operation, grant=None, binding=None):
    conf = configuration()
    if not conf:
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
    paths = {'status':('/v1/status' if ORIGIN is not None else '/v1/status?identity=true'), 'verify':'/v1/grants/verify', 'deliver':'/v1/deliver'}
    try:
        if ORIGIN is None:
            return _pinned_request(conf['gateway_url'], paths[operation], operation, payload, headers)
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
_status_identity = None


def ready():
    """Invoked by authenticated status/enrollment and the delivery worker.
    At most one concurrent probe; callers do not wait on another probe."""
    global _status_until, _status_value, _status_identity
    conf = configuration()
    if not conf:
        return False
    if _status_identity == identity() and time.monotonic() < _status_until:
        return _status_value
    if not _status_lock.acquire(blocking=False):
        return False
    try:
        if _status_identity == identity() and time.monotonic() < _status_until:
            return _status_value
        try:
            status, body = _request('status')
            expected = {'contract': CONTRACT, 'ready': True}
            if ORIGIN is None: expected.update(project_id=conf['project_id'], app_id=conf['app_id'])
            _status_value = status == 200 and body == expected and type(body.get('contract')) is int
        except RelayUnavailable:
            _status_value = False
        _status_identity = identity()
        _status_until = time.monotonic() + (60 if _status_value else 15)
        return _status_value
    finally:
        _status_lock.release()


def verify_grant(grant, binding):
    """Gateway must validate exact grant/binding; expiry cannot exceed seven days."""
    if ORIGIN is None and not ready():
        raise RelayUnavailable()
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
        if ORIGIN is None and not ready():
            return Outcome.UNKNOWN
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
