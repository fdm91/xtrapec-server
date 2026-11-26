"""Keep the decoded RFC822 payload bytes, not a reserialization of headers.

Multipart boundary CRLF belongs to the delimiter (RFC 2046). The outer EML
always remains the authoritative original. Ambiguous/malformed bodies fail
closed for exact nested download rather than silently normalizing evidence.
"""
import base64
import binascii
import quopri
import re
from email import policy
from email.parser import BytesParser

MAX_DEPTH=30
MAX_PARTS=2000

def parse_exact(raw):
    obj=BytesParser(policy=policy.default).parsebytes(raw)
    budget=[MAX_PARTS]
    def visit(part,data,depth):
        budget[0]-=1
        if depth>MAX_DEPTH or budget[0]<0:return
        split=re.search(rb'\r?\n\r?\n',data)
        if not split:return
        body=data[split.end():]
        if part.get_content_type().lower()=='message/rfc822':
            encoding=(part.get('Content-Transfer-Encoding') or '7bit').lower().strip()
            try:
                if encoding=='base64':body=base64.b64decode(re.sub(rb'\s+',b'',body),validate=True)
                elif encoding=='quoted-printable':body=quopri.decodestring(body)
                elif encoding not in ('7bit','8bit','binary'):return
            except (binascii.Error,ValueError):return
            if not body or len(body)>50*1024*1024:return
            # Parse the actual decoded bytes even for encoded RFC822 entities.
            inner=BytesParser(policy=policy.default).parsebytes(body)
            part._xtrapec_exact_payload=body
            part.set_payload([inner]);visit(inner,body,depth+1)
            return
        if part.get_content_maintype()!='multipart':return
        boundary=part.get_boundary()
        if not boundary:return
        try: boundary=boundary.encode('ascii')
        except UnicodeEncodeError:return
        delimiters=list(re.finditer(rb'(?m)^--'+re.escape(boundary)+rb'(--)?[ \t]*(?:\r?\n|\Z)',body))
        children=list(part.iter_parts())
        slices=[]
        for a,b in zip(delimiters,delimiters[1:]):
            if a.group(1):break
            content=body[a.end():b.start()]
            if content.endswith(b'\r\n'):content=content[:-2]
            elif content.endswith(b'\n'):content=content[:-1]
            slices.append(content)
        # No guessed mapping if the MIME parser and byte boundaries disagree.
        if not delimiters or not delimiters[-1].group(1) or len(slices)!=len(children):return
        for child,content in zip(children,slices):visit(child,content,depth+1)
    visit(obj,raw,0)
    return obj
