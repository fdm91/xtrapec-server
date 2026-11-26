"""Trust the socket peer first; never accept client-controlled forwarded IPs from untrusted peers."""
from ipaddress import ip_address,ip_network
from app.models import ClientIPSettings


def normalize_networks(values):
    if len(values)>32:raise ValueError('Too many proxies')
    result=[]
    for value in values:
        net=ip_network(value.strip(),strict=True)
        if net.prefixlen==0:raise ValueError('Wildcard trust prohibited')
        result.append(str(net))
    return list(dict.fromkeys(result))


def config(db):
    row=db.get(ClientIPSettings,1) if db is not None else None
    return {'source':row.source if row else 'peer','trusted_proxies':row.trusted_proxies if row else []}


def resolve_client_ip(request,db=None,settings=None):
    settings=settings if settings is not None else config(db)
    peer=request.client.host if request and request.client else None
    result={'ip':peer,'peer':peer,'source':'peer','reason':'direct'}
    if not peer or settings['source']=='peer':return result
    try:
        addr=ip_address(peer);nets=[ip_network(x) for x in settings['trusted_proxies']]
        trusted=lambda a:any(a.version==n.version and a in n for n in nets)
        if not trusted(addr):return {**result,'reason':'untrusted_peer'}
        # XFF includes all intermediate hops; walk from the known transport peer
        # toward the client, stopping at the first untrusted address. Ignore any
        # prefix injected by an untrusted hop. Reject malformed/oversized chains.
        name='x-forwarded-for' if settings['source']=='xff' else 'x-real-ip'
        raw=request.headers.getlist(name)
        if len(raw)!=1 or len(raw[0])>2048:return {**result,'reason':'missing_or_invalid_header'}
        values=raw[0].split(',')
        if len(values)>32 or (name=='x-real-ip' and len(values)!=1):return {**result,'reason':'missing_or_invalid_header'}
        chain=[ip_address(x.strip()) for x in values]
        if name=='x-real-ip':return {**result,'ip':str(chain[0]),'source':'x-real-ip','reason':'trusted_header'}
        for hop in reversed(chain):
            if not trusted(hop):return {**result,'ip':str(hop),'source':'xff','reason':'trusted_chain'}
        return {**result,'reason':'all_hops_trusted'}
    except (ValueError,TypeError,KeyError):return {**result,'reason':'missing_or_invalid_header'}
