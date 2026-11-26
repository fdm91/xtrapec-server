"""Typed, encrypted configuration of optional managed rclone remotes.
OAuth consent is performed by the operator with the provider's browser flow;
only the resulting token is imported. No arbitrary native rclone options.
"""
import json, re, subprocess
from pathlib import Path
from urllib.parse import urlsplit
from app.config import get_settings
from app.services.backup_format import safe_relative
from app.security import encrypt_secret, decrypt_secret

KINDS={'s3':'s3','sftp':'sftp','sharepoint':'onedrive','gdrive':'drive'}


def mounted_file(name):
    base=Path(get_settings().backup_rclone_config).parent.resolve();path=base/safe_relative(name)
    if not path.resolve().is_relative_to(base) or not path.is_file() or path.is_symlink():raise ValueError('BackupCredentialFileMissing')
    return str(path)


def parse_remote(body,obscure=None):
    if not isinstance(body,dict) or set(body)!={'alias','kind','fields'}:raise ValueError('BackupRemoteInvalid')
    alias=body['alias'];kind=body['kind'];fields=body['fields']
    if not isinstance(alias,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',alias) or kind not in KINDS or not isinstance(fields,dict):raise ValueError('BackupRemoteInvalid')
    if any(not isinstance(v,str) or len(v)>32768 or '\n' in v or '\r' in v or '\x00' in v for v in fields.values()):raise ValueError('BackupRemoteInvalid')
    def required(*keys):
        if any(not fields.get(k,'').strip() for k in keys):raise ValueError('BackupRemoteInvalid')
    def allowed(*keys):
        if not set(fields)<=set(keys):raise ValueError('BackupRemoteInvalid')
    options={'type':KINDS[kind]}
    if kind=='s3':
        allowed('provider','endpoint','region','access_key_id','secret_access_key');required('provider','region','access_key_id','secret_access_key')
        provider=fields['provider']
        if provider not in ('AWS','Other'):raise ValueError('BackupRemoteInvalid')
        endpoint=fields.get('endpoint','')
        if provider=='Other' and not endpoint:raise ValueError('BackupRemoteInvalid')
        if endpoint:
            url=urlsplit(endpoint)
            if url.scheme!='https' or not url.hostname or url.username or url.password or url.query or url.fragment:raise ValueError('BackupTLSRequired')
        options.update(fields,env_auth='false')
    elif kind=='sftp':
        allowed('host','port','user','password','key_file','known_hosts_file');required('host','port','user','known_hosts_file')
        if not 1<=int(fields['port'])<=65535 or not re.fullmatch(r'[A-Za-z0-9.:-]{1,253}',fields['host']):raise ValueError('BackupRemoteInvalid')
        if not fields.get('password') and not fields.get('key_file'):raise ValueError('BackupRemoteInvalid')
        options.update(host=fields['host'],port=fields['port'],user=fields['user'],known_hosts_file=mounted_file(fields['known_hosts_file']),shell_type='none',disable_hashcheck='true',key_use_agent='false')
        if fields.get('key_file'):options['key_file']=mounted_file(fields['key_file'])
        if fields.get('password'):
            if obscure is None:
                def obscure(value):
                    # Password travels via stdin, not command line or logs.
                    return subprocess.run(['rclone','obscure','-'],input=value+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,timeout=10).stdout.strip()
            options['pass']=obscure(fields['password'])
    else:
        allowed('client_id','client_secret','token','root_folder_id','drive_id','team_drive');required('token','root_folder_id')
        token=json.loads(fields['token'])
        if not isinstance(token,dict) or not token.get('access_token') or not token.get('refresh_token') or not isinstance(token.get('refresh_token'),str):raise ValueError('BackupOAuthTokenInvalid')
        options.update({k:fields[k] for k in ('client_id','client_secret','root_folder_id') if fields.get(k)})
        options['token']=json.dumps(token,separators=(',',':'))
        if kind=='sharepoint':
            required('drive_id');options.update(drive_id=fields['drive_id'],drive_type='documentLibrary')
        elif fields.get('team_drive'):options['team_drive']=fields['team_drive']
    return alias,kind,options


def encode(options):return encrypt_secret(json.dumps(options,sort_keys=True,separators=(',',':')))
def decode(value):return json.loads(decrypt_secret(value))
