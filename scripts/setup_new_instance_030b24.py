#!/usr/bin/env python3
"""Interactive NEW installation only. Creates .env 0600, never deploys."""
import base64
import os
import re
import secrets
from pathlib import Path


def main():
    root=Path(__file__).resolve().parent.parent
    target=root/'.env'
    if target.exists() or target.is_symlink():raise SystemExit('Existing .env: no changes made.')
    email=input('Administrator email / Email amministratore: ').strip().lower()
    if not re.fullmatch(r'[a-z0-9._+-]+@[a-z0-9.-]+\.[a-z]{2,63}',email) or len(email)>254:raise SystemExit('Invalid email.')
    domain=input('Public HTTPS hostname / Dominio HTTPS (empty for localhost testing): ').strip().lower()
    if domain and (len(domain)>253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',domain)):raise SystemExit('Invalid hostname.')
    port=input('Local HTTP port [8088]: ').strip() or '8088'
    if not port.isdigit() or not 1024<=int(port)<=65535:raise SystemExit('Invalid port.')
    if input('New independent installation, not an upgrade? [type NEW]: ')!='NEW':raise SystemExit('Cancelled.')
    values={'POSTGRES_DB':'xtrapec','POSTGRES_USER':'xtrapec','POSTGRES_PASSWORD':secrets.token_urlsafe(36),'APP_ENCRYPTION_KEY':base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),'BOOTSTRAP_ADMIN_EMAIL':email,'BOOTSTRAP_ADMIN_PASSWORD':secrets.token_urlsafe(36),'COOKIE_SECURE':'true' if domain else 'false','APP_HTTP_PORT':port,'APP_WEBAUTHN_RP_ID':domain,'APP_WEBAUTHN_ORIGIN':('https://'+domain if domain else ''),'WORKER_IMAP_CONCURRENCY':'1','AUDIT_CHECKPOINT_INTERVAL_HOURS':'0'}
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as out:out.write('# Private configuration: never publish or overwrite.\n'+''.join(f'{k}={v}\n' for k,v in values.items()))
    print('Created private .env. Retrieve initial password securely from this file; back up encryption key independently. No containers started. Follow installation guide and HTTPS preflight.')

if __name__=='__main__':main()
