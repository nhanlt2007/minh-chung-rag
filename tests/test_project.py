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
def client():
    api=create_app(lambda:None,lambda index,q:dict(status='answered'))
    with TestClient(api,base_url=ORIGIN) as c:
        page=c.get('/')
        assert "frame-ancestors 'none'" in page.headers['content-security-policy']
        key=re.search(r'data-session="([^"]+)"',page.text)[1]
        c.headers['Authorization']='Bearer '+key
        yield c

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
