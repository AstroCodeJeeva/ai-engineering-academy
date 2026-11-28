import os, tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

_temp = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(_temp.name) / 'academy.db')
os.environ['JWT_SECRET'] = 'test-only-secret-0123456789-0123456789'
os.environ.pop('AI_API_KEY', None)
from app.main import app, CURRICULUM, engine

@pytest.fixture(scope='module')
def client():
    with TestClient(app) as c: yield c
    engine.dispose()

def account(client, name):
    r=client.post('/api/auth/register',json={'name':name,'email':name+'@example.com','password':'TestPassword123!'})
    assert r.status_code==201, r.text
    return {'Authorization':'Bearer '+r.json()['token']}

@pytest.fixture(scope='module')
def user(client): return account(client,'learner')

def test_health_and_auth(client,user):
    assert client.get('/api/health').json()=={'status':'ok'}
    assert client.get('/api/state').status_code==401
    assert client.get('/api/me',headers=user).json()['name']=='learner'
    assert client.post('/api/auth/login',json={'email':'learner@example.com','password':'wrongpass'}).status_code==401
    assert client.post('/api/auth/login',json={'email':'learner@example.com','password':'TestPassword123!'}).status_code==200
    assert client.post('/api/auth/register',json={'name':'learner','email':'learner@example.com','password':'TestPassword123!'}).status_code==409

def test_curriculum(client,user):
    r=client.get('/api/curriculum',headers=user).json()
    assert len(r['lessons'])==30 and len(r['roadmap'])==12 and len(r['diagnostic'])==18
    assert all('answer' not in q for l in r['lessons'] for q in l['quiz'])
    for lesson in r['lessons']: compile(lesson['example'],f"day{lesson['day']}",'exec')

def test_quiz_and_state(client,user):
    answers=[q['answer'] for q in CURRICULUM['lessons'][0]['quiz']]
    assert client.post('/api/quiz/1',headers=user,json={'answers':[]}).status_code==422
    r=client.post('/api/quiz/1',headers=user,json={'answers':answers}); assert r.status_code==200,r.text
    assert r.json()['score']==len(answers)
    s=r.json()['state']; s['completed']=[1]; s['notes']={'1':'My code attempt'}; s['quiz_scores']={'1':0,'2':99}
    r=client.put('/api/state',headers=user,json=s); assert r.status_code==200,r.text
    assert r.json()['quiz_scores']=={'1':len(answers)}
    assert r.json()['completed']==[1]
    assert client.put('/api/state',headers=user,json=s).status_code==409
    assert client.get('/api/state',headers=user).json()['notes']['1']=='My code attempt'

def test_user_isolation(client,user):
    other=account(client,'other')
    assert client.get('/api/state',headers=other).json()['completed']==[]
    assert client.get('/api/state',headers=user).json()['completed']==[1]

def test_diagnostic(client,user):
    answers=[q['answer'] for q in CURRICULUM['diagnostic']]
    r=client.post('/api/quiz/diagnostic',headers=user,json={'answers':answers}); assert r.status_code==200,r.text
    assert r.json()['state']['diagnostic']==18

def test_tracker_and_study_logs(client,user):
    s=client.get('/api/state',headers=user).json()
    s['logs']=[{'date':'2026-11-28','minutes':90,'notes':'Python'}]
    s['entries']={'projects':[{'id':'p1','title':'SmartSpend','detail':'Plan','status':'In progress','amount':0}]}
    r=client.put('/api/state',headers=user,json=s); assert r.status_code==200,r.text
    assert r.json()['entries']['projects'][0]['title']=='SmartSpend'
    assert r.json()['logs'][0]['minutes']==90
    s=r.json(); s['logs'][0]['minutes']=-1
    assert client.put('/api/state',headers=user,json=s).status_code==422

def test_tutor_fallback(client,user):
    r=client.post('/api/tutor',headers=user,json={'question':'Help with print','lesson':1})
    assert r.status_code==200 and r.json()['mode']=='lesson guide'
