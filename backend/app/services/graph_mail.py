"""Microsoft Graph v1.0 application notification transport (not PEC SMTP)."""
import json
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from uuid import UUID
from app.security import decrypt_secret


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def access_token(config, scope):
    if scope not in ("https://graph.microsoft.com/.default", "https://outlook.office365.com/.default"): raise ValueError("Unsupported scope")
    tenant=str(UUID(config.graph_tenant));client=str(UUID(config.graph_client))
    secret=decrypt_secret(config.graph_secret_encrypted)
    opener=build_opener(NoRedirect())
    form=urlencode({'client_id':client,'client_secret':secret,'scope':scope,'grant_type':'client_credentials'}).encode()
    token_req=Request(f'https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token',data=form,headers={'Content-Type':'application/x-www-form-urlencoded'},method='POST')
    with opener.open(token_req,timeout=15) as response:
        raw=response.read(65537)
        if len(raw)>65536: raise ValueError('Token response too large')
        data=json.loads(raw)
        if str(data.get('token_type','')).casefold()!='bearer':raise ValueError('Invalid OAuth token type')
        token=data['access_token']
    if not isinstance(token,str) or not token or len(token)>32768 or any(ord(c)<33 or ord(c)>126 for c in token):
        raise ValueError('Invalid token response')
    return token


def send_graph(config, recipient, subject, body):
    token=access_token(config,"https://graph.microsoft.com/.default")
    opener=build_opener(NoRedirect())
    payload=json.dumps({'message':{'subject':subject,'body':{'contentType':'Text','content':body},'toRecipients':[{'emailAddress':{'address':recipient}}]},'saveToSentItems':True}).encode()
    request=Request(f'https://graph.microsoft.com/v1.0/users/{quote(config.from_address,safe="")}/sendMail',data=payload,headers={'Content-Type':'application/json','Authorization':'Bearer '+token},method='POST')
    with opener.open(request,timeout=20) as response:
        if response.status!=202: raise RuntimeError('Graph submission not accepted')
    # 202 means accepted for processing, not recipient delivery.
