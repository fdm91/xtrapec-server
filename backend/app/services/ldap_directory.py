"""Strict-TLS LDAP directory adapter: scoped directory synchronization. Offline verifier lives separately in ldap_cache.

Full results are collected before changes; failures must not leave partial memberships.
"""
import ssl
from ldap3 import Server, Connection, Tls, BASE, LEVEL, SUBTREE, ALL, AUTO_BIND_TLS_BEFORE_BIND
from app.security import decrypt_secret
from app.services.ldap_endpoints import select_host


def connection(config, *, user=None, password=None):
    if config.transport not in ('ldaps', 'starttls'):
        raise ValueError('LDAP richiede TLS verificato')
    server = Server(select_host(config), port=config.port,
                    use_ssl=config.transport == 'ldaps', allowed_referral_hosts=[],
                    tls=Tls(validate=ssl.CERT_REQUIRED), get_info=ALL, connect_timeout=8)
    bind_user = user if user is not None else config.bind_dn
    bind_password = password if password is not None else decrypt_secret(config.bind_password_encrypted or '')
    if not bind_user or not bind_password:
        raise ValueError('Credenziali LDAP mancanti')
    return Connection(server,user=bind_user,password=bind_password,auto_bind=(
        AUTO_BIND_TLS_BEFORE_BIND if config.transport=='starttls' else True),
        receive_timeout=15,raise_exceptions=True,auto_referrals=False,read_only=True)


def authenticate(config, user_dn, password):
    if not user_dn or not password: return False
    try:
        conn=connection(config,user=user_dn,password=password)
        try: return bool(conn.bound)
        finally: conn.unbind()
    except Exception:
        return False


def _scalar(row, attr):
    value=row.get('attributes',{}).get(attr)
    return str(value[0] if isinstance(value,list) and value else value or '').strip()


def _list(row, attr):
    value=row.get('attributes',{}).get(attr,[])
    return [str(x) for x in (value if isinstance(value,list) else [value]) if x]


PAGED_CONTROL = '1.2.840.113556.1.4.319'
MAX_ENTRIES = 20000
MAX_PAGES = 1000


def collect_directory(conn, base, query, attrs, scope):
    """Only return a complete, explicitly successful paged search."""
    if not base or not query:
        raise ValueError('BaseDN o filtro LDAP mancante')
    entries, seen = [], set()
    cookie = None
    for _ in range(MAX_PAGES):
        # The ldap3 convenience generator can follow referrals and treats a
        # missing page control as completion. Validate every page ourselves.
        conn.search(search_base=base, search_filter=query,
                    search_scope={"base":BASE,"level":LEVEL,"subtree":SUBTREE}[scope or "subtree"],
                    attributes=sorted(set(attrs)), paged_size=250,
                    paged_criticality=True, paged_cookie=cookie)
        result, response = conn.result, conn.response
        if not isinstance(result, dict) or result.get('result') != 0 or result.get('referrals'):
            raise ValueError('LDAP search incomplete or referred')
        try:
            next_cookie = result['controls'][PAGED_CONTROL]['value']['cookie']
        except (KeyError, TypeError):
            raise ValueError('LDAP paging response missing') from None
        if not isinstance(next_cookie, (bytes, bytearray)) or not isinstance(response, list):
            raise ValueError('LDAP paging response invalid')
        if next_cookie and not response:
            raise ValueError('LDAP paging made no progress')
        for row in response:
            if not isinstance(row, dict) or row.get('type') != 'searchResEntry':
                raise ValueError('LDAP search incomplete or referred')
            dn = row.get('dn')
            if not isinstance(dn, str) or not dn or dn.casefold() in seen:
                raise ValueError('LDAP search duplicate or missing DN')
            seen.add(dn.casefold())
            entries.append(row)
            if len(entries) > MAX_ENTRIES:
                raise ValueError('Ambito LDAP troppo ampio (max 20000 risultati)')
        if not next_cookie:
            return entries
        cookie = bytes(next_cookie)
    raise ValueError('LDAP paging limit exceeded')


def read_directory(config):
    conn=connection(config)
    try:
        user_attrs=[config.username_attribute,config.first_name_attribute,config.last_name_attribute,config.email_attribute,*((config.profile_attribute_mapping or {}).values())]
        group_attrs=[config.group_name_attribute,config.group_member_attribute]
        users=collect_directory(conn,config.users_base_dn,config.user_filter,user_attrs,config.users_scope)
        groups=collect_directory(conn,config.groups_base_dn,config.group_filter,group_attrs,config.groups_scope)
        return users,groups
    finally:
        conn.unbind()
