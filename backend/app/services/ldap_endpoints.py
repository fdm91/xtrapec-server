"""Ordered endpoint selection; fail over only before TLS or credential submission."""
import errno
import socket


def hosts(config):
    primary=config.host
    secondary=getattr(config,'secondary_host',None)
    return [primary]+([secondary] if secondary and secondary.casefold()!=primary.casefold() else [])


def tcp_unreachable(host, port):
    try:
        with socket.create_connection((host,port),timeout=3):
            return False
    except (TimeoutError,socket.gaierror,ConnectionRefusedError):
        return True
    except OSError as exc:
        return exc.errno in (errno.ENETUNREACH,errno.EHOSTUNREACH,errno.ETIMEDOUT)


def select_host(config):
    candidates=hosts(config)
    if len(candidates)==1:
        return candidates[0]  # Preserve legacy single-host bind behaviour.
    for host in candidates:
        if not tcp_unreachable(host,config.port):
            return host
    raise ConnectionError('LDAP endpoints unreachable')
