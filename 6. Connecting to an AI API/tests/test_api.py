import json
from types import SimpleNamespace
from unittest.mock import Mock, MagicMock
import httpx
import openai
import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.llm import service, client

api = TestClient(app)
VALID = json.dumps({'category':'billing','urgency':'normal','confidence':0.9,'reason':'Duplicate charge.'})
INVALID = VALID.replace('billing', 'unknown')

@pytest.fixture(autouse=True)
def configure(monkeypatch, tmp_path):
    monkeypatch.setenv('LLM_STUB','0')
    monkeypatch.setenv('LLM_ENABLED','true')
    monkeypatch.setattr(client, 'ROOT', tmp_path)

def test_bad_input(monkeypatch):
    call = Mock(side_effect=AssertionError('must not call model'))
    monkeypatch.setattr(service,'complete',call)
    for body in ({}, {'text':1}, {'text':'  '}, {'text':'a'*2001}):
        response = api.post('/triage',json=body)
        assert response.status_code == 400 and 'text' in response.text
    call.assert_not_called()

def test_stub(monkeypatch):
    monkeypatch.setenv('LLM_STUB','1')
    call = Mock()
    monkeypatch.setattr(service,'complete',call)
    assert api.post('/triage',json={'text':'hello'}).json()['category']=='other'
    call.assert_not_called()

def test_kill_switch(monkeypatch):
    monkeypatch.setenv('LLM_ENABLED','false')
    call = Mock()
    monkeypatch.setattr(service,'complete',call)
    assert api.post('/triage',json={'text':'hello'}).status_code==503
    call.assert_not_called()

def test_valid(monkeypatch):
    call = Mock(return_value='```json\n'+VALID+'\n```')
    monkeypatch.setattr(service,'complete',call)
    assert api.post('/triage',json={'text':'duplicate charge'}).json()==json.loads(VALID)
    assert call.call_count==1

def test_repair(monkeypatch):
    call=Mock(side_effect=[INVALID,VALID])
    monkeypatch.setattr(service,'complete',call)
    assert api.post('/triage',json={'text':'duplicate charge'}).status_code==200
    assert call.call_count==2 and call.call_args.kwargs['repair_count']==1
    assert 'Validation error' in call.call_args.args[0][-1]['content']

def test_quarantine(monkeypatch,tmp_path):
    call=Mock(return_value=INVALID)
    monkeypatch.setattr(service,'complete',call)
    r=api.post('/triage',json={'text':'duplicate charge'})
    assert r.status_code==422 and call.call_count==2
    assert INVALID not in r.text
    record=json.loads((tmp_path/'logs/quarantine.jsonl').read_text())
    assert record['raw_output']==INVALID

def mock_provider(monkeypatch, side_effect):
    sdk=MagicMock()
    create=sdk.return_value.__enter__.return_value.chat.completions.create
    create.side_effect=side_effect
    monkeypatch.setattr(client,'OpenAI',sdk)
    monkeypatch.setattr(client.time,'sleep',Mock())
    return sdk,create

@pytest.mark.parametrize('status',[400,401,403])
def test_no_retry(monkeypatch,tmp_path,status):
    request=httpx.Request('POST','http://localhost')
    error=openai.APIStatusError('bad',response=httpx.Response(status,request=request),body=None)
    sdk,create=mock_provider(monkeypatch,error)
    assert api.post('/triage',json={'text':'test'}).status_code==502
    assert create.call_count==1 and sdk.call_args.kwargs['max_retries']==0
    assert sdk.call_args.kwargs['timeout']==30
    assert len((tmp_path/'logs/cost.jsonl').read_text().splitlines())==1

def test_timeout(monkeypatch):
    sdk,create=mock_provider(monkeypatch,openai.APITimeoutError(request=httpx.Request('POST','http://localhost')))
    assert api.post('/triage',json={'text':'test'}).status_code==504
    assert create.call_count==4 and client.time.sleep.call_count==3

@pytest.mark.parametrize('status',[429,503])
def test_retry_and_log(monkeypatch,tmp_path,status):
    request=httpx.Request('POST','http://localhost')
    error=openai.APIStatusError('retry',response=httpx.Response(status,request=request,headers={'Retry-After':'2'}),body=None)
    result=SimpleNamespace(usage=SimpleNamespace(prompt_tokens=100,completion_tokens=30),model='test-model',choices=[SimpleNamespace(message=SimpleNamespace(content=VALID))])
    sdk,create=mock_provider(monkeypatch,[error,result])
    assert api.post('/triage',json={'text':'test'}).status_code==200
    assert create.call_count==2
    if status==429: client.time.sleep.assert_called_once_with(2)
    records=[json.loads(line) for line in (tmp_path/'logs/cost.jsonl').read_text().splitlines()]
    assert records[1]['input_tokens']==100 and records[1]['output_tokens']==30
