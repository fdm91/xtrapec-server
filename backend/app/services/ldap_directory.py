"""Strict-TLS LDAP directory adapter: scoped directory synchronization. Offline verifier lives separately in ldap_cache.

Full results are collected before changes; failures must not leave partial memberships.
"""
import ssl
from ldap3 import Server, Connection, Tls, BASE, LEVEL, SUBTREE, ALL, AUTO_BIND_TLS_BEFORE_BIND
from ldap3.utils.conv import escape_filter_chars
from app.security import decrypt_secret
from app.services.ldap_endpoints import select_host


def connection(config, *, user=None, password=None):
    if config.transport not in ('ldaps', 'starttls'):
        raise ValueError('LDAP richiede TLS verificato')
    server = Server(select_host(config), port=config.port,
                    use_ssl=config.transport == 'ldaps',
                    tls=Tls(validate=ssl.CERT_REQUIRED), get_info=ALL, connect_timeout=8)
    bind_user = user if user is not None else config.bind_dn
    bind_password = password if password is not None else decrypt_secret(config.bind_password_encrypted or '')
    if not bind_user or not bind_password:
        raise ValueError('Credenziali LDAP mancanti')
    return Connection(server,user=bind_user,password=bind_password,auto_bind=(
        AUTO_BIND_TLS_BEFORE_BIND if config.transport=='starttls' else True),
        receive_timeout=15,raise_exceptions=True)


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


def read_directory(config):
    conn=connection(config)
    try:
        user_attrs=[config.username_attribute,config.first_name_attribute,config.last_name_attribute,config.email_attribute,*((config.profile_attribute_mapping or {}).values())]
        group_attrs=[config.group_name_attribute,config.group_member_attribute]
        def collect(base, query, attrs, scope):
            if not base or not query: raise ValueError('BaseDN o filtro LDAP mancante')
            entries=[]
            for row in conn.extend.standard.paged_search(search_base=base, search_filter=query,
                    search_scope={"base":BASE,"level":LEVEL,"subtree":SUBTREE}[scope or "subtree"], attributes=list(set(attrs)),paged_size=250,generator=True):
                if row.get('type')=='searchResEntry':
                    entries.append(row)
                    if len(entries)>20000: raise ValueError('Ambito LDAP troppo ampio (max 20000 risultati)')
            return entries
        users=collect(config.users_base_dn,config.user_filter,user_attrs,config.users_scope)
        groups=collect(config.groups_base_dn,config.group_filter,group_attrs,config.groups_scope)
        return users,groups
    finally:
        conn.unbind()
