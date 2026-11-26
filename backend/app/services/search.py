"""Bounded indexed word search and deterministic keyset cursors; ACL remains in caller."""
import base64
import binascii
import json
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import func, literal_column, Text, cast, and_, or_
from app.models import Message

from sqlalchemy import select, type_coerce
from sqlalchemy.dialects.postgresql import JSONB
from fastapi import HTTPException
from app.services.pec_crypto import blind,word_tokens


def token_predicate(column,tokens,dialect):
    if not tokens:return False
    if dialect=='postgresql':return type_coerce(column,JSONB).contains(list(tokens))
    if dialect=='sqlite':
        return and_(*(select(1).select_from(v).where(v.c.value==token).correlate(Message).exists() for token in tokens for v in [func.json_each(column).table_valued('value').alias()]))
    raise ValueError('Unsupported database')


def word_predicate(q,dialect='postgresql'):
    return token_predicate(Message.search_tokens,sorted(blind('word',w) for w in word_tokens(q)),dialect)


def bounded_matches(db,query,model,fields,predicate):
    # Only scan rows selected by caller's ACL and structural predicates.
    max_rows=25000
    ids=[]
    rows=db.execute(query.with_only_columns(model.id,*fields,maintain_column_froms=True).limit(max_rows+1)).yield_per(100)
    for i,row in enumerate(rows):
        if i>=max_rows:raise HTTPException(422,'Restringi la ricerca con casella o intervallo date')
        if predicate(*row[1:]):ids.append(row[0])
    return model.id.in_(ids)


def contains(value,needle):
    return needle.strip().casefold() in (json.dumps(value,ensure_ascii=False) if isinstance(value,(list,dict)) else str(value or '')).casefold()


def encode_cursor(message):
    at=message.received_at
    if at.tzinfo is None: at=at.replace(tzinfo=timezone.utc)
    return base64.urlsafe_b64encode(json.dumps([at.isoformat(),message.id],separators=(',',':')).encode()).decode().rstrip('=')

def cursor_predicate(cursor):
    if len(cursor)>256: raise ValueError('cursor too long')
    try:
        value=json.loads(base64.b64decode(cursor+'='*(-len(cursor)%4),altchars=b'-_',validate=True))
        if not isinstance(value,list) or len(value)!=2 or not all(isinstance(x,str) for x in value): raise ValueError('invalid cursor')
        at=datetime.fromisoformat(value[0]); mid=str(UUID(value[1]))
        if at.tzinfo is None: raise ValueError('missing timezone')
    except (ValueError,TypeError,binascii.Error,OverflowError) as exc:
        raise ValueError('invalid cursor') from exc
    return or_(Message.received_at < at, and_(Message.received_at == at,Message.id < mid))


def contact_predicate(email,dialect):
    return token_predicate(Message.contact_tokens,[blind('contact',email.strip().casefold())],dialect)
