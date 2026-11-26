"""Synthetic PostgreSQL concurrency: a fresh proof cannot authorize two mutations."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from fastapi import HTTPException
import pytest
from test_collaboration_040 import lab
from admin_proof_helper import authorize,request
from app.models import User,Session,LoginChallenge
from app.routes import users
from app.schemas import UserUpdate
from app.security import token_hash


def test_concurrent_admin_proof_single_use(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    if db.bind.dialect.name!='postgresql':pytest.skip('PostgreSQL concurrency only')
    proof=authorize(db,admin,alice.id,'deactivate')
    actor_id,target_id,session_id=admin.id,alice.id,proof.state.session.id
    token=proof.headers['X-XtraPEC-Admin-Proof'];db.commit()
    factory=sessionmaker(bind=db.get_bind(),expire_on_commit=False)
    gate=Barrier(2)
    def run(i):
        with factory() as s:
            actor=s.get(User,actor_id);sess=s.get(Session,session_id)
            r=request(sess,token);gate.wait(timeout=15)
            try:
                users.update_user(target_id,UserUpdate(active=False),r,actor,s)
                return 200
            except HTTPException as exc:
                s.rollback();return exc.status_code
    with ThreadPoolExecutor(max_workers=2) as pool: result=list(pool.map(run,range(2)))
    assert sorted(result)==[200,403],result
    db.expire_all()
    assert not db.get(User,target_id).active
    assert db.scalar(select(LoginChallenge.id).where(LoginChallenge.token_hash==token_hash(token))) is None
