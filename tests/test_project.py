import re
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from app.core import ROOT, DOCS, Lexical, validate, tokens
from app.server import create_app, ORIGIN
from tools.check import verify

def test_snapshot():
    verify()

def test_sources():
    assert len(DOCS)==len({d['id'] for d in DOCS})==43
    for d in DOCS:
        assert urlparse(d['source']).hostname=='github.com'
        assert re.fullmatch(r'https://github.com/nhanlt2007/nhanlt2007/blob/[a-f0-9]{40}/.+',d['source'])
    assert tokens('Độ chính xác 5-NN')==tokens('do chinh xac knn')
    assert max(Lexical(DOCS).scores('zzzqqq'))==0

@pytest.mark.parametrize('raw,expected',[
    ('{}','unverified'),('bad','unverified'),
    ('{"answer":"","ids":[]}','insufficient'),
    ('{"answer":"30 người","ids":["D01"]}','answered'),
    ('{"answer":"32 người","ids":["D01"]}','unverified'),
    ('{"answer":"30 người","ids":["D02"]}','unverified'),
    ('{"answer":"https://example.org","ids":["D01"]}','unverified'),
    ('{"answer":"CNN","ids":["D01"]}','unverified')
])
def test_checks(raw,expected):
    assert validate(raw,DOCS[:1])['status']==expected

@pytest.fixture
def client(tmp_path):
    keyfile=tmp_path/'runtime'/'key'
    api=create_app(lambda:None,lambda index,q:dict(status='answered'),keyfile)
    with TestClient(api,base_url=ORIGIN) as c:
        page=c.get('/')
        assert "frame-ancestors 'none'" in page.headers['content-security-policy']
        key=keyfile.read_text()
        assert key not in page.text
        assert keyfile.stat().st_mode & 0o777 == 0o600
        c.headers['Authorization']='Bearer '+key
        yield c
    assert not keyfile.exists()

def test_request(client):
    ask='/v1/ask'
    payload={'question':'Mô hình nào?'}
    assert client.post(ask,json=payload).status_code==200
    assert client.post(ask,json=payload,headers={'Authorization':''}).status_code==401
    for field in ['Origin','Host','Sec-Fetch-Site']:
        r=client.post(ask,json=payload,headers={field:'untrusted.example'})
        assert r.status_code==403 and 'access-control-allow-origin' not in r.headers
    assert client.post(ask,content='text').status_code==415
    assert client.post(ask,json={'question':'a'*2050}).status_code==413
    for q in ['  ','x'*361]:
        assert client.post(ask,json={'question':q}).status_code==422
    assert client.post(ask,json=dict(payload,model='other')).status_code==422
    assert client.get('/app/core.py').status_code==404
    assert client.get('/.env').status_code==404
    assert client.get('/docs').status_code==404

def test_budget(client):
    for i in range(13):
        r=client.post('/v1/ask',json={'question':'Dữ liệu gì?'})
        assert r.status_code==(429 if i==12 else 200)

def test_public_files():
    assert 'data-session=""' in (ROOT/'docs/index.html').read_text()
    for f in (ROOT/'docs').iterdir():
        assert '127.0.0.1' not in f.read_text()
        assert 'localhost' not in f.read_text()

def test_browser_requires_fresh_ticket(client):
    ticket=client.post('/v1/ticket').json()['ticket']
    header={'Authorization':'Bearer '+ticket}
    assert client.post('/v1/session',headers=header).status_code==401
    header['Origin']=ORIGIN
    key=client.post('/v1/session',headers=header).json()['key']
    assert client.post('/v1/session',headers=header).status_code==401
    client.headers['Authorization']='Bearer '+key
    client.headers['Origin']=ORIGIN
    assert client.post('/v1/ticket').status_code==404
    assert client.post('/v1/ask',json={'question':'abc'}).status_code==200
    assert client.get('/.runtime/control').status_code==404

def test_expired_ticket(client,monkeypatch):
    import app.server
    from types import SimpleNamespace
    clock=SimpleNamespace(monotonic=lambda:0)
    monkeypatch.setattr(app.server,'time',clock)
    ticket=client.post('/v1/ticket').json()['ticket']
    clock.monotonic=lambda:46
    r=client.post('/v1/session',headers={'Origin':ORIGIN,'Authorization':'Bearer '+ticket})
    assert r.status_code==401
    assert r.headers['cache-control']=='no-store'

def test_domain_guard_and_fraction():
    evidence=[dict(id='A',text='Hồi quy logistic đúng 17/36 lượt.')]
    assert validate('{"answer":"17","ids":["A"]}',evidence,'Cây quyết định?')['status']=='unverified'
    assert validate('{"answer":"17 lượt trên tổng số 36 lượt","ids":["A"]}',evidence)['answer']=='17/36 lượt'
    assert validate('{"answer":"17/31","ids":["A"]}',evidence)['status']=='unverified'

def test_local_and_static_pages_are_separate(client):
    assert 'data-session="local"' in client.get('/').text
    for page in ['/index.html', '/qa.html']:
        r=client.get(page)
        assert r.status_code==200 and 'data-session=""' in r.text
        assert client.headers['Authorization'].split()[-1] not in r.text
    for path in ['/.runtime/control','/reports/preview.jpg','/lab.py','/.git/config']:
        assert client.get(path).status_code==404


def test_session_rotation_and_expiry(client,monkeypatch):
    import app.server
    from types import SimpleNamespace
    now=[100]
    monkeypatch.setattr(app.server,'time',SimpleNamespace(monotonic=lambda:now[0]))
    def start():
        ticket=client.post('/v1/ticket').json()['ticket']
        h={'Origin':ORIGIN,'Authorization':'Bearer '+ticket}
        return client.post('/v1/session',headers=h).json()['key']
    def ask(key, origin=True):
        headers={'Authorization':'Bearer '+key}
        if origin:
            headers['Origin']=ORIGIN
        return client.post('/v1/ask',headers=headers,json={'question':'Chào bạn'}).status_code
    old=start()
    assert ask(old,False)==401
    assert ask(old)==200
    key=start()
    assert old!=key and ask(old)==401
    now[0]+=900
    assert ask(key)==401
    key=start()
    for _ in range(5):
        now[0]+=700
        assert ask(key)==200
    now[0]+=100
    assert ask(key)==401


def test_reject_session_bodies_and_query(client):
    assert client.post('/v1/ticket',json={'data':'test'}).status_code==400
    assert client.post('/v1/ask?key=test',json={'question':'SVM?'}).status_code==400


def test_selection_trusts_only_cards():
    from app.core import extract
    for raw in ('{"ids":["D01","D01"]}', '{"ids":["Z99"]}', '{"ids":[true]}',
                '{"ids":["D01"],"answer":"free text"}','{"ids":[],"ids":["D01"]}'):
        assert validate(extract(raw,DOCS[:1]),DOCS[:1])['status']=='unverified'
    row=validate(extract('{"ids":["D01"]}',DOCS[:1]),DOCS[:1])
    assert row['answer']==DOCS[0]['text']
