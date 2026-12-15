"""Exercise the actual worker call order using a disposable application DB."""
from contextlib import contextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
import pytest
from app import worker
from app.models import Mailbox
from app.services import provider_runtime
from test_impersonation_040rc3 import lab


@pytest.fixture
def loop(lab,monkeypatch):
    maker,ids,_=lab
    calls=[]
    control=SimpleNamespace(uncertain=False,prior=False,fail_sync=False)
    @contextmanager
    def guard(box_id):
        assert box_id==ids['box']
        calls.append('lock')
        with maker() as db:yield db
    class Retention:
        def __init__(self,db):
            self.journal=SimpleNamespace(uncertain=lambda *a,**k: control.uncertain)
        def tick(self,box_id,*,before_sync=False):
            calls.append('reconcile' if before_sync else 'retention')
            if before_sync and control.prior:return {'state':'restored'}
    def sync(db,box):
        calls.append('sync')
        if control.fail_sync:raise RuntimeError('synthetic')
        box.last_sync_at=datetime.now(timezone.utc);box.last_error=None;db.commit()
        return 0
    monkeypatch.setattr(worker,'mailbox_session',guard)
    monkeypatch.setattr(worker,'sync_mailbox',sync)
    monkeypatch.setattr(worker,'create_notifications',lambda *a,**k:None)
    monkeypatch.setattr(provider_runtime,'ProviderRuntime',Retention)
    return maker,ids,calls,control


def test_worker_reconciles_then_syncs_then_runs_at_most_one_new_operation(loop):
    _,ids,calls,_=loop
    assert worker._sync_one(ids['box'],datetime.now(timezone.utc))==0
    assert calls==['lock','reconcile','sync','retention']


def test_worker_unresolved_append_holds_cursor_and_skips_sync(loop):
    maker,ids,calls,control=loop
    control.uncertain=True
    with maker() as db:before=db.get(Mailbox,ids['box']).next_uid
    assert worker._sync_one(ids['box'],datetime.now(timezone.utc))==1
    assert calls==['lock','reconcile']
    with maker() as db:assert db.get(Mailbox,ids['box']).next_uid==before


def test_worker_sync_failure_never_mutates_and_reconciled_cycle_no_second_operation(loop):
    maker,ids,calls,control=loop
    control.fail_sync=True
    assert worker._sync_one(ids['box'],datetime.now(timezone.utc))==1
    assert calls==['lock','reconcile','sync']
    with maker() as db:db.get(Mailbox,ids['box']).last_sync_at=None;db.commit()
    calls.clear();control.fail_sync=False;control.prior=True
    assert worker._sync_one(ids['box'],datetime.now(timezone.utc))==0
    assert calls==['lock','reconcile','sync']
