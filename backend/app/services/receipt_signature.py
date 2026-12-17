"""Bounded, on-demand CMS signature integrity check on original EML bytes.

No provider trust list, revocation or signing-time validation is implied. The
signed entity must itself contain recognized PEC receipt XML. Outer transport
headers are not signed and never treated as cryptographic correlation proof.
"""
from email import policy
from email.parser import BytesParser
import hashlib
import hmac
import subprocess
import tempfile
from threading import BoundedSemaphore
from pathlib import Path
from app.services.receipts import extract_receipt, normalize_id

MAX_BYTES = 16 * 1024 * 1024
_VERIFY_SLOTS = BoundedSemaphore(2)


def _hash_matches(raw: bytes, expected_sha256: str | None) -> bool:
    return expected_sha256 is None or hmac.compare_digest(hashlib.sha256(raw).hexdigest(), expected_sha256)


def _signed_matches(signed: dict, expected: dict | None) -> bool:
    if not expected:return True
    reference = normalize_id(expected.get('original_message_id'))
    recipient = expected.get('recipient')
    return bool(reference and recipient and signed.get('recipient') and
                signed.get('receipt_type') == expected.get('receipt_type') and
                normalize_id(signed.get('original_message_id')) == reference and
                signed['recipient'].casefold() == recipient.casefold())


def verify_receipt_integrity(path: Path, *, expected_sha256: str | None=None) -> str:
    if not _VERIFY_SLOTS.acquire(blocking=False):
        return 'unavailable'
    try:
        if path.stat().st_size > MAX_BYTES:
            return 'too_large'
        raw = path.read_bytes()
        if len(raw)>MAX_BYTES: return 'too_large'
        if not _hash_matches(raw,expected_sha256):return 'invalid'
        outer = BytesParser(policy=policy.default).parsebytes(raw)
        content_type = outer.get_content_type().lower()
        if content_type not in {'multipart/signed','application/pkcs7-mime','application/x-pkcs7-mime'}:
            return 'unsigned'
        if content_type == 'multipart/signed' and (outer.get_param('protocol') or '').lower() not in {'application/pkcs7-signature','application/x-pkcs7-signature'}:
            return 'unsupported'
        # No network, no shell, no trust shortcut presented as provider trust.
        # -noverify skips chain verification ONLY, not cryptographic signatures.
        with tempfile.TemporaryDirectory(prefix='xtrapec-cms-') as tmp:
            target = Path(tmp)/'signed.mime'
            result = subprocess.run(['openssl','cms','-verify','-inform','SMIME','-noverify','-out',str(target)],
                input=raw,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=False)
            if result.returncode != 0:
                return 'invalid'
            if not target.is_file() or target.stat().st_size>MAX_BYTES:
                return 'unsupported'
            signed = extract_receipt(target.read_bytes())
            if not signed:
                return 'unsupported'
            return 'integrity_valid'
    except (FileNotFoundError, OSError, ValueError, subprocess.TimeoutExpired):
        return 'unavailable'
    finally:
        _VERIFY_SLOTS.release()


def verify_receipt_trust(path: Path, expected:dict|None=None, *, expected_sha256: str|None=None, envelope=False) -> str:
    """Current-time PKIX+CRL verification against explicitly configured anchors.

    A signed receipt is not a validated timestamp or legal preservation service.
    Missing/expired CRLs and invalid chains fail closed. No network or OS trust.
    """
    from app.config import get_settings
    configured=get_settings().pec_trust_bundle
    if not configured:return 'not_configured'
    if not _VERIFY_SLOTS.acquire(blocking=False):return 'unavailable'
    try:
        bundle=Path(configured)
        if not bundle.is_file() or not 0<bundle.stat().st_size<=MAX_BYTES:return 'unavailable'
        if path.stat().st_size>MAX_BYTES:return 'too_large'
        with path.open('rb') as source:
            raw=source.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:return 'too_large'
        if not _hash_matches(raw,expected_sha256):return 'not_validated'
        # Capture the CA/CRL bundle once; verification must use the same bytes
        # even if an administrator rotates the original file during the check.
        with bundle.open('rb') as source:
            trust_data=source.read(MAX_BYTES+1)
        if not 0<len(trust_data)<=MAX_BYTES:return 'unavailable'
        with tempfile.TemporaryDirectory(prefix='xtrapec-trust-') as tmp:
            target=Path(tmp)/'signed.mime'
            anchor=Path(tmp)/'trust.pem'
            anchor.write_bytes(trust_data)
            # Do not set -partial_chain, -no_check_time, -noverify, -purpose any
            # or load public system CAs. All non-anchor chain certificates need CRLs.
            result=subprocess.run(['openssl','cms','-verify','-inform','SMIME',
                '-CAfile',str(anchor),'-no-CApath','-no-CAstore','-purpose','smimesign',
                '-crl_check_all','-out',str(target)],input=raw,stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,timeout=10,check=False)
            if result.returncode!=0:return 'not_validated'
            if not target.is_file() or target.stat().st_size>MAX_BYTES:return 'not_validated'
            if envelope:
                from app.services.mime import parse_daticert_xml
                from app.services.pec_transport import envelope_kind
                signed_entity = BytesParser(policy=policy.default).parsebytes(target.read_bytes())
                kind, _ = envelope_kind(signed_entity, parse_daticert_xml)
                return 'chain_crl_current_valid' if kind == 'posta-certificata' else 'not_validated'
            signed=extract_receipt(target.read_bytes())
            if not signed:return 'not_validated'
            # For reconciliation, only signed data, not an outer transport
            # header, may establish the reference and single recipient.
            if not _signed_matches(signed,expected):
                return 'signed_evidence_mismatch'
            return 'chain_crl_current_valid'
    except (OSError,ValueError,subprocess.TimeoutExpired):return 'unavailable'
    finally:_VERIFY_SLOTS.release()


def verify_historical(path: Path, receipt_id: str, expected:dict|None=None, *, expected_sha256:str|None=None, timestamp_path:Path|None=None) -> dict:
    """RFC3161 proof of existence at a validated time, not a claimed signingTime.
    Explicit archived PEC and TSA CA/CRL bundles; no network or system CA.
    The detached TSR must bind the exact stored EML, not a reserialized MIME.
    """
    from datetime import datetime, timezone
    from uuid import UUID
    import os, re
    from app.config import get_settings
    cfg=get_settings();failure=lambda code:{'historical':code,'evidence_time':None}
    if not all((cfg.pec_historical_bundle,cfg.pec_tsa_bundle,cfg.pec_timestamp_dir)):
        return failure('not_configured')
    if not _VERIFY_SLOTS.acquire(blocking=False):return failure('unavailable')
    try:
        name=str(UUID(receipt_id)); root=Path(cfg.pec_timestamp_dir).resolve()
        ts=timestamp_path if timestamp_path is not None else root/(name+'.tsr');pec=Path(cfg.pec_historical_bundle);tsa=Path(cfg.pec_tsa_bundle)
        if not ts.is_file():return failure('timestamp_missing')
        if ts.is_symlink() or ts.stat().st_size>1024*1024:return failure('not_validated')
        if not all(p.is_file() and 0<p.stat().st_size<=MAX_BYTES for p in (pec,tsa,path)):return failure('unavailable')
        with tempfile.TemporaryDirectory(prefix='xtrapec-history-') as tmp:
            # Snapshot the exact evidence and message so concurrent file replacement cannot split checks.
            raw=path.read_bytes();stamp=ts.read_bytes()
            if len(raw)>MAX_BYTES or len(stamp)>1024*1024:return failure('too_large')
            if not _hash_matches(raw,expected_sha256):return failure('not_validated')
            # Pin trust material for both checks to avoid inconsistent validation during rotation.
            pec_data=pec.read_bytes();tsa_data=tsa.read_bytes()
            if not all(0<len(data)<=MAX_BYTES for data in (pec_data,tsa_data)):return failure('unavailable')
            pec=Path(tmp)/'pec-trust.pem';pec.write_bytes(pec_data)
            tsa=Path(tmp)/'tsa-trust.pem';tsa.write_bytes(tsa_data)
            eml=Path(tmp)/'receipt.eml';eml.write_bytes(raw)
            proof=Path(tmp)/'evidence.tsr';proof.write_bytes(stamp)
            env={**os.environ,'LC_ALL':'C'}
            parsed=subprocess.run(['openssl','ts','-reply','-in',str(proof),'-text'],capture_output=True,timeout=10,env=env)
            if parsed.returncode or len(parsed.stdout)>65536:return failure('not_validated')
            match=re.search(rb'^Time stamp: (.+) GMT$',parsed.stdout,re.M)
            if not match:return failure('not_validated')
            value=match.group(1).decode('ascii')
            fmt='%b %d %H:%M:%S.%f %Y' if '.' in value else '%b %d %H:%M:%S %Y'
            at=datetime.strptime(value,fmt).replace(tzinfo=timezone.utc)
            if at>datetime.now(timezone.utc):return failure('not_validated')
            options=['-crl_check_all','-attime',str(int(at.timestamp()))]
            empty=Path(tmp)/'empty-ca';empty.mkdir()
            # ts accepts explicit CA locations, unlike cms it does not support -no-CApath/-no-CAstore.
            tsa_env={**env,'SSL_CERT_FILE':str(tsa),'SSL_CERT_DIR':str(empty)}
            verified=subprocess.run(['openssl','ts','-verify','-data',str(eml),'-in',str(proof),'-CAfile',str(tsa),'-CApath',str(empty),'-CAstore',str(tsa),*options],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,env=tsa_env)
            if verified.returncode:return failure('not_validated')
            signed=Path(tmp)/'signed.mime'
            verified=subprocess.run(['openssl','cms','-verify','-inform','SMIME','-in',str(eml),'-CAfile',str(pec),'-no-CApath','-no-CAstore',*options,'-purpose','smimesign','-out',str(signed)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
            if verified.returncode or not signed.is_file() or signed.stat().st_size>MAX_BYTES:return failure('not_validated')
            data=extract_receipt(signed.read_bytes())
            if not data:return failure('not_validated')
            if not _signed_matches(data,expected):return failure('signed_evidence_mismatch')
            return {'historical':'timestamp_chain_crl_valid','evidence_time':at.isoformat()}
    except (OSError,ValueError,UnicodeError,subprocess.TimeoutExpired):return failure('unavailable')
    finally:_VERIFY_SLOTS.release()
