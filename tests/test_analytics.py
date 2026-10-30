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

@pytest.mark.parametrize('endpoint',['overview','sellers','cohorts'])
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
    assert ("SELECT set_config('work_mem',%s,true)",(f'{settings.ANALYTICS_WORK_MEM_MB}MB',)) in calls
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


@pytest.mark.parametrize('empty',[False,True])
def test_overview_snapshot_includes_real_prior_and_no_raw_buyer_rows(client,monkeypatch,empty):
    from app.routers.analytics import OVERVIEW_SQL,OVERVIEW_KPI_SQL,SELLERS_SQL
    calls=[]
    class Cursor:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def execute(self,sql,args=None):self.sql=sql;calls.append((sql,args))
        async def fetchone(self):
            if self.sql==OVERVIEW_KPI_SQL:return 2,1,1,Decimal('4.00')
            return date(2016,9,5),date(2026,10,23),datetime(2026,10,30,tzinfo=timezone.utc)
        async def fetchall(self):
            if self.sql==SELLERS_SQL:
                return [] if empty else [(UUID(PRINCIPAL),'City','SP',1,Decimal('10.10'),Decimal('.20'))]
            return [('total','',0,0,0),('month','2018-01',0,0,0)] if empty else [
                ('total','',3,Decimal('10.10'),Decimal('.20')),('status','delivered',1,0,0),('status','canceled',1,0,0),('status','unavailable',1,0,0),
                ('month','2018-01',1,Decimal('10.10'),0),('category','books',0,Decimal('10.10'),0),('region','SP',0,Decimal('10.10'),0)]
    class Conn:
        def cursor(self):return Cursor()
    @asynccontextmanager
    async def connection():yield Conn()
    monkeypatch.setattr('app.routers.analytics.get_db_connection',connection)
    response=client.get('/api/v1/analytics/overview?start=2018-01-01&end=2018-01-31',headers=headers())
    assert response.status_code==200,response.text
    d=response.json();assert response.headers['Cache-Control']=='no-store'
    assert 'READ ONLY' in calls[0][0]
    assert d['previous']['gmvCents']==400
    assert d['previous']['start']=='2017-12-01' and d['previous']['end']=='2017-12-31'
    assert d['eligibleOrders']==(0 if empty else 1)
    assert d['gmvCents']==(0 if empty else 1010)
    assert d['aovCents']==(None if empty else 1010)
    assert d['cancellationRate']==(None if empty else 1/3)
    assert 'user_id' not in response.text and 'customer_token' not in response.text


@pytest.mark.parametrize('memory',[3,33])
def test_analytics_memory_budget_is_bounded(memory):
    from app.config import Settings
    from pydantic import ValidationError
    with pytest.raises(ValidationError):Settings(ANALYTICS_WORK_MEM_MB=memory)
