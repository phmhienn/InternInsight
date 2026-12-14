"""Each run uses synthetic data in a fresh rolled-back local PostgreSQL schema."""
import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from server import db
from server.app import app

PW='dummy-pass-2026'
DAY='2026-12-14'


@pytest.fixture(scope='module')
def trial():
    assert not os.environ.get('DATABASE_URL'), 'Run against the isolated local development cluster'
    from psycopg import sql
    schema='test_'+uuid4().hex
    real=db.connect
    with real(True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        conn.execute(sql.SQL('SET search_path TO {}').format(sql.Identifier(schema)))
        db.migrate(conn)
        db.migrate(conn)
        db.seed(conn,PW)
    def connect():
        conn=real(True)
        conn.execute(sql.SQL('SET search_path TO {}').format(sql.Identifier(schema)))
        return conn
    db.connect=connect
    yield
    db.connect=real
    with real(True) as conn:
        conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))


class Client:
    def __init__(self, user=None):
        self.client=TestClient(app)
        self.csrf=self.client.get('/api/v1/auth/csrf').json()['token']
        if user:
            self.login(user)

    def call(self,path,body=None,status=200,method=None,key=None):
        r=self.client.request(method or ('POST' if body is not None else 'GET'),'/api/v1'+path,
            headers={'Origin':'http://testserver','X-CSRF-Token':self.csrf,'Idempotency-Key':key or str(uuid4())},json=body)
        assert r.status_code==status,(path,r.status_code,r.text[:300])
        return r.json() if r.content else None

    def login(self,user,passw=PW,status=200):
        return self.call('/auth/login',dict(username=user,password=passw),status)

    def roster(self,sid):
        return {e['participantCode']:e for e in self.call(f'/studies/{sid}/participants')['items']}


@pytest.fixture
def setup(trial):
    admin=Client('admin')
    sid=next(s['id'] for s in admin.call('/studies')['items'] if s['code']=='UTT')
    return admin,sid,admin.roster(sid)


def session(e,kind='FOCUS'):
    return dict(participantId=e['participantId'],studyId=e['studyId'],sessionType=kind,
        experimentDate=DAY,timezone='Asia/Ho_Chi_Minh',audio=dict(condition='NO_SOUND'),
        startedAt=DAY+'T22:00:00+07:00',endedAt=DAY+'T22:15:00+07:00')


def test_05(setup):
    admin,sid,_=setup
    u=admin.call('/users',dict(username='temp',role='STAFF',temporaryPassword=PW),201)
    t=Client()
    t.login('temp','incorrect',401)
    assert t.login('temp')['user']['mustChangePassword']
    t.call('/studies',status=403)
    assert t.client.post('/api/v1/auth/logout').status_code==403
    saved=t.client.cookies.get('session')
    t.call('/me/change-password',dict(currentPassword=PW,newPassword=PW+'2'),204)
    t.client.cookies.set('session',saved)
    t.call('/me',status=401)
    t.client.cookies.clear()
    t=Client()
    t.login('temp',PW+'2')
    saved=t.client.cookies.get('session')
    t.call('/auth/logout',{},204)
    t.client.cookies.set('session',saved)
    t.call('/me',status=401)
    t=Client()
    t.login('temp',PW+'2')
    admin.call('/users/'+u['id'],dict(version=2,active=False),method='PATCH')
    t.call('/me',status=401)


def test_06(setup):
    admin,sid,people=setup
    admin.call('/participants',dict(participantCode='p01'),409)
    admin.call(f'/studies/{sid}/participants',dict(participantId=people['P01']['participantId']),409)
    nv=Client('nv1')
    body=session(people['P03'])
    one=nv.call('/sessions',body,201,key='same')
    assert nv.call('/sessions',body,201,key='same')['id']==one['id']
    nv.call('/sessions',body|{'sessionType':'SLEEP'},409,key='same')
    assert one['participantId']==people['P03']['participantId'] and one['currentRevision']['createdBy']==nv.call('/me')['user']['id']


def test_07(setup):
    admin,sid,p=setup
    one=Client('p01')
    for c in [one,Client('nv1')]:
        assert 'P02' not in c.roster(sid)
        c.call('/participants/'+p['P02']['participantId'],status=404)
        c.call('/sessions',session(p['P02']),404)
    Client('nv2').call('/sessions',session(p['P01']),403)
    Client('nv1').call('/enrollments/'+p['P01']['id']+'/surveys',status=403)
    assert not Client('nv1').call('/me')['assignments'][0]['canReview']


def test_08(setup):
    a,_,p=setup
    study=a.call('/studies',dict(code='NEW',name='Test',defaultTimezone='Asia/Ho_Chi_Minh'),201)
    url='/studies/'+study['id']
    e=a.call(url+'/participants',dict(participantId=p['P01']['participantId']),201)
    a.call('/sessions',session(e),409)
    a.call(url,dict(status='RUNNING'),405,'PATCH')
    a.call(url+'/start',dict(version=1))
    s=a.call('/sessions',session(e),201)
    a.call(url+'/close',dict(version=2))
    a.call('/sessions',session(e),409)
    assert a.call('/sessions/'+s['id'])['id']==s['id']
    a.call(url+'/reopen',dict(version=3),422)
    assert a.call(url+'/reopen',dict(version=3,reason='test'))['status']=='RUNNING'
    assert a.call('/audit-logs')['items'][0]['metadata']['reason']=='test'


def test_09(setup):
    a,sid,p=setup
    one=Client('p01')
    e=p['P01']
    body=session(e)
    s=one.call('/sessions',body,201)
    assert one.call('/sessions',body,201)['id']!=s['id']
    one.call('/sessions',body|{'endedAt':DAY+'T21:00:00+07:00'},422)
    a.call('/sessions',session(e,'SLEEP')|{'endedAt':'2026-12-15T07:00:00+07:00'},201)
    url='/sessions/'+s['id']
    patch=dict(version=1,fields=dict(deviceModel='Model A'),changeReason='edit')
    one.call(url+'/metadata',patch,200,'PATCH')
    a.call(url+'/metadata',patch,409,'PATCH')
    assert one.call(url+'/revisions')['total']==2
    sched='/enrollments/'+e['id']+'/schedule'
    data=dict(version=1,items=[dict(experimentDate=DAY,sessionType='FOCUS',expectedCount=2)])
    a.call(sched,data,200,'PUT')
    a.call(sched,data,409,'PUT')
    days=one.call(f"/calendar?studyId={sid}&participantId={e['participantId']}&from={DAY}&to={DAY}")['days']
    assert days[0]['expectedCount']==2 and len(days[0]['sessions'])==2 and len(days[1]['sessions'])==1


def test_10(setup):
    a,sid,p=setup
    nv=Client('nv1')
    e=p['P01']
    s=nv.call('/sessions',session(e),201)
    grant=next(r for r in nv.call('/me')['assignments'] if r['enrollmentId']==e['id'])
    a.call('/assignments/'+grant['id']+'/revoke',dict(reason='test'))
    assert 'P01' not in nv.roster(sid)
    nv.call('/sessions/'+s['id'],status=404)
    nv.call(f"/calendar?studyId={sid}&participantId={e['participantId']}&from={DAY}&to={DAY}",status=404)
    assert a.call('/audit-logs')['items'][0]['action']=='REVOKE'
    assert a.call('/sessions/'+s['id'])['currentRevision']['createdByName']=='nv1'


def test_surveys(setup):
    a,sid,p=setup
    one=Client('p01')
    e=p['P01']
    uri='/enrollments/'+e['id']+'/surveys'
    pre=dict(kind='PRE',experimentDate=DAY,recordedAt=DAY+'T16:00:00+07:00',answers=dict(focus=6))
    prior=one.call(uri,pre,201)
    late=one.call(uri,pre|dict(recordedAt=DAY+'T15:59:00+07:00'),201)
    for kind in ('FOCUS','SLEEP'):
        s=one.call('/sessions',session(e,kind),201)
        post=dict(kind=kind,sessionId=s['id'],priorId=prior['id'],experimentDate=DAY,
                  recordedAt='2026-12-15T07:00:00+07:00',answers={'focus':8} if kind=='FOCUS' else {'quality':9})
        one.call(uri,post|dict(priorId=late['id']),422)
        one.call(uri,post|dict(answers={'audio':'Không','help':5}),422)
        one.call(uri,post,201)
        one.call(uri,post,409)
    one.call(uri,pre|dict(replacesId=prior['id']),201)
    assert sum(r['stale'] for r in one.call(uri))==2
    Client('p02').call(uri,status=404)
    a.call(uri,status=403)
