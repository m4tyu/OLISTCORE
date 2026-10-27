from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID
import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from app.main import app
from app.config import settings
from app.routers.analytics import bounds, cents

PRINCIPAL='11111111-1111-1111-1111-111111111111'

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings,'JWT_SECRET',SecretStr('test-analytics-secret-'*3))
    return TestClient(app)

def headers(role='analyst',expired=False):
    claims={'sub':PRINCIPAL,'role':role,'exp':datetime.now(timezone.utc)+timedelta(minutes=-1 if expired else 5),'iss':settings.JWT_ISSUER,'aud':settings.JWT_AUDIENCE}
    return {'Authorization':'Bearer '+jwt.encode(claims,settings.JWT_SECRET.get_secret_value(),algorithm='HS256')}

@pytest.mark.parametrize('endpoint',['sellers','cohorts'])
def test_analyst_access_does_not_accept_buyers_or_expired_tokens(client,endpoint):
    url=f'/api/v1/analytics/{endpoint}?start=2018-01-01&end=2018-08-31'
    assert client.get(url).status_code==401
    assert client.get(url,headers=headers('buyer')).status_code==403
    assert client.get(url,headers=headers(expired=True)).status_code==401

def test_analyst_cannot_use_buyer_profile_route(client):
    assert client.get('/api/v1/buyers/source/profile',headers=headers()).status_code==403

@pytest.mark.parametrize('start,end',[('2018-03-01','2018-02-01'),('2010-01-01','2020-01-01'),('2018-02-30','2018-03-01')])
def test_range_validation(client,start,end):
    assert client.get(f'/api/v1/analytics/sellers?start={start}&end={end}',headers=headers()).status_code==422

def mock_db(monkeypatch,records):
    captured=[]
    class Cursor:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def execute(self,sql,args=None):captured.append((sql,args))
        async def fetchone(self):return date(2016,9,5),date(2026,10,23),datetime(2026,10,28,tzinfo=timezone.utc)
        async def fetchall(self):return records
    class Conn:
        def cursor(self):return Cursor()
    @asynccontextmanager
    async def connection():yield Conn()
    monkeypatch.setattr('app.routers.analytics.get_db_connection',connection)
    return captured

def test_seller_exact_cents_parameters_and_read_only_transaction(client,monkeypatch):
    calls=mock_db(monkeypatch,[(UUID(PRINCIPAL),'City','SP',2,Decimal('10.10'),Decimal('0.20'))])
    response=client.get('/api/v1/analytics/sellers?start=2018-01-01&end=2018-01-31',headers=headers())
    assert response.status_code==200,response.text
    payload=response.json()
    assert payload['gmvCents']==1010 and payload['sellers'][0]['freightCents']==20
    assert payload['meta']['source']=='postgresql'
    assert response.headers['Cache-Control']=='no-store'
    assert 'READ ONLY' in calls[0][0] and 'REPEATABLE READ' in calls[0][0]
    assert calls[-1][1]['stop']==datetime(2018,2,1,tzinfo=timezone.utc)

def test_cohort_future_mask_partial_month_and_canonical_aggregates(client,monkeypatch):
    calls=mock_db(monkeypatch,[(date(2018,1,1),2,1,date(2018,1,1),2),(date(2018,1,1),2,1,date(2018,2,1),1)])
    response=client.get('/api/v1/analytics/cohorts?start=2018-01-01&end=2018-02-15&horizon=3',headers=headers())
    assert response.status_code==200,response.text
    payload=response.json();row=payload['rows'][0]
    assert payload['observationEnd']=='2018-02-15' # excludes 2026 test checkout follow-up
    assert payload['buyers']==2 and payload['repeatBuyers']==1
    assert row['cells'][1]=={'age':1,'count':1,'rate':0.5,'partial':True}
    assert row['cells'][2]['count'] is None and row['cells'][2]['rate'] is None
    assert PRINCIPAL not in response.text and 'customer_token' not in response.text
    assert calls[-1][1]['stop_observation']==datetime(2018,2,16,tzinfo=timezone.utc)

def test_cutoff_and_horizon_validation(client,monkeypatch):
    mock_db(monkeypatch,[])
    for query in ['horizon=25','observation_end=9999-12-31']:
        assert client.get('/api/v1/analytics/cohorts?start=2018-01-01&end=2018-02-15&'+query,headers=headers()).status_code==422

def test_empty_cohort_is_explicit(client,monkeypatch):
    mock_db(monkeypatch,[])
    body=client.get('/api/v1/analytics/cohorts?start=2018-01-01&end=2018-02-01',headers=headers()).json()
    assert body['rows']==[] and body['buyers']==0 and body['repeatRate'] is None

def test_browser_monetary_overflow_is_rejected():
    assert cents(Decimal('0.01'))==1
    from fastapi import HTTPException
    with pytest.raises(HTTPException):cents(Decimal('90071992547409.92'))
