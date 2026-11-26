"""Opt-in bounded offline verifier. Never stores LDAP plaintext or decryptable passwords.
Fallback only if initial TCP connectivity fails; never after a bind/TLS rejection.
Admin accounts excluded, strong factor enrollment required, no sliding expiry.
"""
from datetime import datetime,timedelta,timezone
from app.services.ldap_endpoints import hosts, tcp_unreachable
from app.security import hash_password, verify_password
from app.services.strong_auth import enrolled


def clear_cache(user):
    user.ldap_cache_hash=None;user.ldap_cache_expires_at=None


def server_unreachable(config):
    # Offline authentication is permitted only when every configured endpoint
    # is unreachable before any TLS or bind operation.
    return all(tcp_unreachable(host,config.port) for host in hosts(config))


def authenticate_cached(db,config,user,password):
    from app.services.ldap_directory import authenticate
    now=datetime.now(timezone.utc)
    hours=config.cache_hours or 0
    eligible=bool(hours and user.active and not user.admin_disabled and user.role!='admin' and enrolled(db,user))
    if not eligible:clear_cache(user)
    if eligible and server_unreachable(config):
        expires=user.ldap_cache_expires_at
        if expires and expires.tzinfo is None:expires=expires.replace(tzinfo=timezone.utc)
        valid=bool(expires and expires>now and user.ldap_cache_hash and verify_password(password,user.ldap_cache_hash))
        return valid,valid
    # Reachable directory is always authoritative, including invalid passwords, disabled accounts and TLS errors.
    valid=authenticate(config,user.ldap_dn,password)
    clear_cache(user)
    if valid and eligible and 12<=len(password)<=200:
        user.ldap_cache_hash=hash_password(password)
        user.ldap_cache_expires_at=now+timedelta(hours=min(hours,24))
    return valid,False
