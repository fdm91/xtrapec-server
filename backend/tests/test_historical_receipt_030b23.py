from pathlib import Path
import subprocess,shutil
from email.message import EmailMessage
from xml.sax.saxutils import escape
from uuid import uuid4
from app.config import get_settings
from app.services.receipt_signature import verify_historical, verify_receipt_trust
import pytest

@pytest.mark.skipif(shutil.which('openssl') is None,reason='OpenSSL unavailable')
def test_synthetic_timestamp_and_revocation(tmp_path,monkeypatch):
 p=tmp_path;(p/'newcerts').mkdir();(p/'index.txt').write_text('');(p/'serial').write_text('1000\n');(p/'crlnumber').write_text('1000\n');(p/'tsserial').write_text('01\n')
 (p/'ca.cnf').write_text(f'''[ca]
default_ca = local
[local]
dir = {p}
database = $dir/index.txt
new_certs_dir = $dir/newcerts
certificate = $dir/ca.pem
private_key = $dir/ca.key
serial = $dir/serial
crlnumber = $dir/crlnumber
default_md = sha256
default_days = 10
default_crl_days = 2
policy = policy_any
unique_subject = no
[policy_any]
commonName = supplied
[smime]
basicConstraints = critical,CA:false
keyUsage = critical,digitalSignature
extendedKeyUsage = emailProtection
[tsa]
basicConstraints = critical,CA:false
keyUsage = critical,digitalSignature
extendedKeyUsage = critical,timeStamping
[tsa_config]
serial = $dir/tsserial
crypto_device = builtin
signer_cert = $dir/tsa.pem
certs = $dir/ca.pem
signer_key = $dir/tsa.key
signer_digest = sha256
default_policy = 1.2.3.4.5
digests = sha256
accuracy = secs:1
ordering = no
tsa_name = yes
ess_cert_id_chain = no
'''.replace('[tsa_config]\nserial = $dir/','[tsa_config]\nserial = '+str(p)+'/').replace('signer_cert = $dir/','signer_cert = '+str(p)+'/').replace('certs = $dir/','certs = '+str(p)+'/').replace('signer_key = $dir/','signer_key = '+str(p)+'/'))
 def run(*args):
  r=subprocess.run(['openssl',*args],cwd=p,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
  if r.returncode: raise RuntimeError(r.stderr.decode())
  return r.stdout
 run('req','-new','-x509','-newkey','rsa:2048','-nodes','-keyout','ca.key','-out','ca.pem','-days','30','-subj','/CN=Test CA','-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign')
 for name,ext in [('signer','smime'),('tsa','tsa')]:
  run('req','-new','-newkey','rsa:2048','-nodes','-keyout',name+'.key','-out',name+'.csr','-subj','/CN=Test '+name)
  run('ca','-batch','-config','ca.cnf','-extensions',ext,'-in',name+'.csr','-out',name+'.pem','-notext')
 run('ca','-config','ca.cnf','-gencrl','-out','crl.pem')
 (p/'bundle.pem').write_bytes((p/'ca.pem').read_bytes()+(p/'crl.pem').read_bytes())
 e=EmailMessage();e['Subject']='Receipt';e.set_content('Receipt body');e.add_attachment(b'<postacert tipo="avvenuta-consegna"><dati><msgid>&lt;one@example.test&gt;</msgid><destinatari>b@example.test</destinatari><consegna>b@example.test</consegna></dati></postacert>',maintype='application',subtype='xml',filename='daticert.xml');(p/'body.mime').write_bytes(e.as_bytes())
 run('cms','-sign','-in','body.mime','-signer','signer.pem','-inkey','signer.key','-out','receipt.eml','-outform','SMIME','-md','sha256')
 rid=str(uuid4());run('ts','-query','-data','receipt.eml','-sha256','-cert','-out','request.tsq');run('ts','-reply','-config','ca.cnf','-section','tsa_config','-queryfile','request.tsq','-out',rid+'.tsr')
 cfg=get_settings();monkeypatch.setattr(cfg,'pec_historical_bundle',str(p/'bundle.pem'));monkeypatch.setattr(cfg,'pec_tsa_bundle',str(p/'bundle.pem'));monkeypatch.setattr(cfg,'pec_timestamp_dir',str(p))
 result=verify_historical(p/'receipt.eml',rid);assert result['historical']=='timestamp_chain_crl_valid'
 original=(p/'receipt.eml').read_bytes()
 import hashlib
 digest=hashlib.sha256(original).hexdigest()
 exact={'receipt_type':'avvenuta-consegna','original_message_id':'<one@example.test>','recipient':'b@example.test'}
 assert verify_historical(p/'receipt.eml',rid,exact,expected_sha256=digest)['historical']=='timestamp_chain_crl_valid'
 assert verify_historical(p/'receipt.eml',rid,{**exact,'recipient':'other@example.test'},expected_sha256=digest)['historical']=='signed_evidence_mismatch'
 assert verify_historical(p/'receipt.eml',rid,expected_sha256='0'*64)['historical']=='not_validated'
 # Configured current trust must bind exact EML and validate the signed recipient.
 monkeypatch.setattr(cfg,'pec_trust_bundle',str(p/'bundle.pem'))
 assert verify_receipt_trust(p/'receipt.eml',exact,expected_sha256=digest)=='chain_crl_current_valid'
 assert verify_receipt_trust(p/'receipt.eml',{**exact,'recipient':'other@example.test'},expected_sha256=digest)=='signed_evidence_mismatch'
 assert verify_receipt_trust(p/'receipt.eml',expected_sha256='0'*64)=='not_validated'
 (p/'ca-only.pem').write_bytes((p/'ca.pem').read_bytes())
 monkeypatch.setattr(cfg,'pec_trust_bundle',str(p/'ca-only.pem'))
 assert verify_receipt_trust(p/'receipt.eml',exact,expected_sha256=digest)=='not_validated'
 monkeypatch.setattr(cfg,'pec_trust_bundle',str(p/'bundle.pem'))

 # Import independently obtained proof; no replacement of an existing response.
 from app.cli.import_receipt_timestamp import import_evidence
 from app.models import PecReceipt,Message
 from types import SimpleNamespace
 proof=p/(rid+'.tsr');source=p/'external.tsr';source.write_bytes(proof.read_bytes());proof.unlink()
 rec=SimpleNamespace(receipt_message_id='inbound');incoming=SimpleNamespace(direction='inbound',eml_sha256=digest,raw_path='receipt.eml')
 fake_db=SimpleNamespace(get=lambda model,key:rec if model is PecReceipt else incoming if model is Message else None)
 monkeypatch.setattr('app.cli.import_receipt_timestamp.resolve_eml',lambda value:p/'receipt.eml')
 assert import_evidence(fake_db,rid,source)['status']=='imported'
 assert import_evidence(fake_db,rid,source)['status']=='already_present'
 assert proof.read_bytes()==source.read_bytes()
 (p/'receipt.eml').write_bytes(original+b'altered');assert verify_historical(p/'receipt.eml',rid)['historical']=='not_validated';print('PASS synthetic RFC3161 exact EML binding and tampering rejection')

 (p/'receipt.eml').write_bytes(original)
 run('ca','-config','ca.cnf','-revoke','signer.pem');run('ca','-config','ca.cnf','-gencrl','-out','crl.pem')
 (p/'bundle.pem').write_bytes((p/'ca.pem').read_bytes()+(p/'crl.pem').read_bytes())
 run('ts','-reply','-config','ca.cnf','-section','tsa_config','-queryfile','request.tsq','-out',rid+'.tsr')
 assert verify_historical(p/'receipt.eml',rid)['historical']=='not_validated'

 assert verify_receipt_trust(p/'receipt.eml',exact,expected_sha256=digest)=='not_validated'
