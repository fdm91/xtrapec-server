"""Synthetic HTTP/security tests; no live databases or accounts."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from app.http_security import PrivateAPIHeaders


def test_private_api_headers_on_success_errors_and_streaming():
    app = FastAPI()

    @app.get('/api/private')
    def private():
        return {'ok': True}

    @app.get('/api/forbidden')
    def forbidden():
        raise HTTPException(403, 'synthetic')

    @app.get('/api/stream')
    def stream():
        return StreamingResponse(iter([b'a', b'b']), headers={'Cache-Control': 'public, max-age=600'})

    @app.get('/api/boom')
    def boom():
        raise RuntimeError('synthetic')

    @app.get('/public')
    def public():
        return {'ok': True}

    with TestClient(PrivateAPIHeaders(app), raise_server_exceptions=False) as c:
        for path, status in [('/api/private', 200), ('/api/forbidden', 403), ('/api/missing', 404), ('/api/stream', 200), ('/api/boom', 500)]:
            r = c.get(path)
            assert r.status_code == status
            assert r.headers.get_list('cache-control') == ['no-store']
            assert r.headers['x-content-type-options'] == 'nosniff'
        assert c.get('/api/stream').content == b'ab'
        assert 'cache-control' not in c.get('/public').headers


def test_sql_parameters_not_disclosed_by_sqlalchemy():
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import DBAPIError
    from app.database import engine as app_engine
    import pytest
    assert app_engine.hide_parameters is True
    eng = create_engine('sqlite+pysqlite:///:memory:', hide_parameters=True)
    try:
        with eng.connect() as c, pytest.raises(DBAPIError) as exc:
            c.execute(text('select * from nonexistent where id=:secret'), {'secret':'synthetic-secret-must-not-leak'})
        assert 'synthetic-secret-must-not-leak' not in str(exc.value)
    finally:
        eng.dispose()
