"""Bounded, read-only Docker Hub checks; never access Docker or apply updates."""
import json
import platform
import re
import threading
from urllib.parse import urlsplit
from app.services.upgrade_path import plan, version_key
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from app.config import get_settings

VERSION = '0.8.3'
NOTES = {
    'it': ['Integrazione notifiche Android: registrazione per sessione e coda, recapito subordinato al gateway ufficiale e all’APK compatibile.', 'Rifiuti di assegnazione visibili agli amministratori e ai gestori autorizzati.', 'Interfaccia compatta, firme dinamiche e distribuzione mirata, verifica MFA per azioni amministrative.', 'Bozze automatiche, firme obbligatorie e predefinite, MFA, policy password e audit.', 'Sorgenti in sviluppo, non ancora approvati per la distribuzione.', 'Assegnazioni, firme, sola risposta, CCN, blocco risposta e bozze di gruppo.', 'Importazione storica PST e riconciliazione tardiva delle ricevute.', 'Corpo HTML con anteprima e controllo della visibilità della posta inviata.', 'Impersonificazione amministrativa in sola consultazione con verifica TOTP o passkey.', 'Assegnatari ritirati esclusi dalla vista operativa; dialog dedicati, composer ampio e tooltip assegnatari.', 'Risposte alle PEC storiche e ricerca globale delle impostazioni.', 'Modalità aziendale o privata permanente, rubrica con conversazioni, arrivo su tutti gli stati e correzioni mobile.', 'Regole modificabili, ricerca ordinata, notifiche e visibilità per casella, recupero protetto delle credenziali.'],
    'en': ['Android push integration: session registration and outbox; delivery requires the official gateway and compatible APK.', 'Assignment rejections visible to administrators and authorized mailbox managers.', 'Compact interface, dynamic and selectively distributed signatures, fresh MFA for administrative actions.', 'Draft autosave, mandatory and default signatures, MFA, password policy and audit.', 'Development source, not approved for distribution.', 'Assignments, signatures, reply-only permissions, Bcc, reply leases and group drafts.', 'Historical PST import and late receipt reconciliation.', 'HTML body preview and controlled Sent visibility.', 'Read-only administrative impersonation with fresh TOTP or passkey verification.', 'Retired assignees excluded from active views; focused dialogs, wider composer and assignee tooltips.', 'Historical PEC replies and global settings search.', 'Permanent enterprise or private mode, contact conversations, all incoming states by default and mobile layout fixes.', 'Editable rules, clearer search, per-mailbox notification and visibility settings, protected account recovery.'],
}
REPOSITORIES = ('xtrapec-api', 'xtrapec-web')
TAG = re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(alpha|beta|rc)\.(0|[1-9]\d*))?$')
DIGEST = re.compile(r'^sha256:[0-9a-f]{64}$')
NAMESPACE = re.compile(r'^[a-z0-9][a-z0-9_-]{1,62}$')
_lock = threading.Lock()
_cache = None
_cache_key = None
_expiry = 0.0


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def architecture():
    return {'x86_64':'amd64','aarch64':'arm64','amd64':'amd64','arm64':'arm64'}.get(platform.machine().lower())


def get_json(path, deadline):
    remaining = deadline-time.monotonic()
    if remaining <= 0:
        raise TimeoutError()
    # Fixed HTTPS origin; no redirects, no externally supplied URLs/proxies/tokens.
    opener=build_opener(ProxyHandler({}),NoRedirect())
    with opener.open(Request('https://hub.docker.com'+path,headers={'Accept':'application/json','User-Agent':'XtraPEC-update-check'}),timeout=min(4,remaining)) as response:
        data=response.read(1048577)
    if len(data)>1048576 or time.monotonic()>deadline:
        raise ValueError('invalid response')
    return json.loads(data)


def image_digest(tag, arch):
    if not isinstance(tag,dict) or tag.get('tag_status','active')!='active':
        return None
    values=set()
    for image in tag.get('images') or []:
        if (image.get('os')=='linux' and image.get('architecture')==arch and image.get('status','active')=='active'
                and isinstance(image.get('digest'),str) and DIGEST.fullmatch(image['digest'])):
            values.add(image['digest'])
    return next(iter(values)) if len(values)==1 else None


def find_versions(namespace, repo, arch, deadline, fetch=None, channel="latest"):
    fetch = fetch or get_json
    base=f'/v2/namespaces/{namespace}/repositories/{repo}/tags'
    latest=image_digest(fetch(base+'/'+channel,deadline),arch)
    if latest is None:
        raise ValueError('latest digest missing or ambiguous')
    matches=set()
    # Only the recent two pages; never follow arbitrary server-supplied URLs.
    for page in (1,2):
        data=fetch(f'{base}?page_size=100&page={page}',deadline)
        rows=data.get('results')
        if not isinstance(rows,list) or len(rows)>100:
            raise ValueError('malformed response')
        matches.update(row['name'] for row in rows if isinstance(row,dict) and version_key(row.get('name')) is not None and image_digest(row,arch)==latest)
        if not data.get('next'):
            break
    return matches,latest


def check(namespace, installed, arch, fetch=None, channel='latest'):
    result={'state':'unavailable','latest_version':None,'digests':{},'checked_at':datetime.now(timezone.utc).isoformat()}
    if not namespace:
        return {**result,'state':'not_configured'}
    if channel not in ('latest','stable') or not NAMESPACE.fullmatch(namespace) or not arch or version_key(installed) is None:
        return result
    try:
        deadline=time.monotonic()+12
        a,ad=find_versions(namespace,REPOSITORIES[0],arch,deadline,fetch,channel)
        b,bd=find_versions(namespace,REPOSITORIES[1],arch,deadline,fetch,channel)
        # Both latest tags must resolve to the same explicit version; no claims based
        # on the highest unrelated prerelease or one half of an in-progress push.
        common=a & b
        if channel=='stable':common={v for v in common if version_key(v)[3]==3}
        if not common:
            return {**result,'state':'inconsistent'}
        newest=max(common,key=version_key)
        current=version_key(installed);remote=version_key(newest)
        return {**result,'state':'available' if remote>current else 'current' if remote==current else 'ahead',
                'latest_version':newest,'digests':{'api':ad,'web':bd}}
    except HTTPError as exc:
        return {**result,'state':'not_published' if exc.code==404 else 'rate_limited' if exc.code==429 else 'unavailable'}
    except (URLError,OSError,ValueError,KeyError,TypeError,AttributeError):
        return result


class ReleaseRedirect(HTTPRedirectHandler):
    max_redirections=2
    max_repeats=1
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!='https' or u.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com') or u.username or u.password or u.port not in (None,443):
            raise ValueError('unexpected release redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def get_manifest(version):
    if version_key(version) is None:raise ValueError('invalid version')
    url=f'https://github.com/fdm91github/xtrapec/releases/download/v{version}/upgrade-manifest.json'
    opener=build_opener(ProxyHandler({}),ReleaseRedirect())
    with opener.open(Request(url,headers={'Accept':'application/json','User-Agent':'XtraPEC-update-check'}),timeout=5) as response:
        body=response.read(262145)
    if len(body)>262144:raise ValueError('oversized manifest')
    return json.loads(body)


def checked_release(namespace,installed,arch,channel):
    result=check(namespace,installed,arch,channel=channel)
    target=result.get('latest_version')
    result['upgrade']={'state':'not_required','steps':[]}
    if result['state']=='available':
        result['release_url']=f'https://github.com/fdm91github/xtrapec/releases/tag/v{target}'
        result['dockerhub_url']=f'https://hub.docker.com/r/{namespace}/xtrapec-api/tags'
        try:
            result['upgrade']=plan(get_manifest(target),installed,target,arch,namespace,result['digests'],{'0.8.3':'037_mobile_push','0.8.2':'036_rule_run_reports'}.get(installed,'024_storage_monitor'))
        except (HTTPError,URLError,OSError,ValueError,TypeError,KeyError,AttributeError):
            result['upgrade']={'state':'unverified','steps':[]}
    return result


_next_auto=0.0
_stale_at=0.0


def information(*, refresh=False, automatic=False):
    global _cache,_cache_key,_expiry,_next_auto,_stale_at
    cfg=get_settings();arch=architecture();channel=getattr(cfg,'update_channel','latest')
    key=(cfg.update_image_namespace,cfg.app_version,arch,channel)
    base={'version':cfg.app_version,'notes':NOTES if cfg.app_version==VERSION else {'it':[],'en':[]},
          'channel':channel,'architecture':arch,'automatic':getattr(cfg,'update_auto_check',True) and bool(cfg.update_image_namespace)}
    empty={'state':'not_checked' if cfg.update_image_namespace else 'not_configured','latest_version':None,'checked_at':None,'digests':{}}
    if not _lock.acquire(blocking=False):return {**base,'updates':{**empty,'state':'checking'}}
    try:
        if key!=_cache_key:
            _cache=None;_cache_key=key;_expiry=0.0;_next_auto=0.0;_stale_at=0.0
        now=time.monotonic()
        if (refresh or (automatic and base['automatic'])) and now>=_expiry and (not automatic or now>=_next_auto):
            _cache=checked_release(*key);now=time.monotonic()
            good=_cache['state'] in ('available','current','ahead') and _cache.get('upgrade',{}).get('state')!='unverified'
            _expiry=now+(900 if good else 120)
            _next_auto=now+(21600 if good else 900)
            _stale_at=_next_auto+900
        updates=_cache or empty
        if _cache and now>=_stale_at:updates={**updates,'state':'stale'}
        return {**base,'updates':updates}
    finally:_lock.release()


def automatic_loop(stop):
    # One thread in the API process; independent of login and of PEC worker.
    # Event.wait makes shutdown interruptible; never joins a remote request indefinitely.
    if stop.wait(2):return
    while not stop.is_set():
        try:information(automatic=True)
        except Exception:
            import logging
            logging.getLogger(__name__).warning('Scheduled release check failed')
        if stop.wait(60):return
