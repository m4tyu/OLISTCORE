from contextlib import asynccontextmanager
from datetime import datetime,timedelta,timezone
from uuid import UUID
import json
import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from psycopg import Error
from app.main import app
from app.config import settings
from app.schemas.order import OrderCreateRequest
from conftest import BUYER,TOKEN,PRODUCT,SELLER

def payload():
    return dict(user_id=BUYER,customer_token=TOKEN,estimated_delivery_date='2026-10-30T00:00:00Z',items=[dict(order_item_id=1,product_id=PRODUCT,seller_id=SELLER,price='10.00',freight_value='0.00')],payments=[dict(payment_sequential=1,payment_type='credit_card',payment_installments=1,payment_value='10.00')])

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings,'JWT_SECRET',SecretStr('s'*48))
    return TestClient(app) # no lifespan: DB calls are explicitly mocked

def headers(buyer=BUYER,expired=False):
    token=jwt.encode(dict(sub=buyer,exp=datetime.now(timezone.utc)+timedelta(minutes=-1 if expired else 5),iss=settings.JWT_ISSUER,aud=settings.JWT_AUDIENCE),settings.JWT_SECRET.get_secret_value(),algorithm='HS256')
    return {'Authorization':'Bearer '+token}

def test_authentication_and_ownership(client):
    assert client.post('/api/v1/orders/checkout',json=payload()).status_code==401
    assert client.post('/api/v1/orders/checkout',json=payload(),headers=headers(expired=True)).status_code==401
    assert client.post('/api/v1/orders/checkout',json=payload(),headers=headers('99999999-9999-9999-9999-999999999999')).status_code==403

@pytest.mark.parametrize('field,value',[('price','100000000.00'),('price','0.001'),('order_item_id',40000)])
def test_database_bounds(field,value):
    body=payload(); body['items'][0][field]=value
    with pytest.raises(ValidationError): OrderCreateRequest.model_validate(body)

def test_duplicate_sequences():
    body=payload(); body['items']*=2
    with pytest.raises(ValidationError): OrderCreateRequest.model_validate(body)

def test_checkout_contract(client,monkeypatch):
    captured={}
    class Cursor:
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def execute(self,sql,args): captured.update(sql=sql,args=args)
        async def fetchone(self): return UUID(BUYER),'10.00','COMMITTED'
    class Conn:
        def cursor(self): return Cursor()
    @asynccontextmanager
    async def connection(): yield Conn()
    monkeypatch.setattr('app.routers.orders.get_db_connection',connection)
    response=client.post('/api/v1/orders/checkout',json=payload(),headers=headers())
    assert response.status_code==201,response.text
    assert len(captured['args'])==5
    assert captured['args'][1]==TOKEN

@pytest.mark.parametrize('code,expected',[('22023',400),('P0002',404),('P0001',422),('XX000',500)])
def test_error_mapping_does_not_leak_sql(client,monkeypatch,code,expected):
    @asynccontextmanager
    async def connection():
        error=Error('PRIVATE SQL AND PASSWORD'); error.sqlstate=code
        raise error
        yield
    monkeypatch.setattr('app.routers.orders.get_db_connection',connection)
    response=client.post('/api/v1/orders/checkout',json=payload(),headers=headers())
    assert response.status_code==expected
    assert 'PRIVATE' not in response.text

def test_readiness_checks_database(client,monkeypatch):
    @asynccontextmanager
    async def unavailable():
        raise RuntimeError('not initialized')
        yield
    monkeypatch.setattr('app.main.get_db_connection',unavailable)
    assert client.get('/health').status_code==200
    assert client.get('/ready').status_code==503


def test_body_size_is_bounded(client):
    assert client.post('/api/v1/orders/checkout',content=b'x'*(1048576+1)).status_code==413

def test_profile_is_one_authorized_query(client,monkeypatch):
    captured=[]
    class Cursor:
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def execute(self,sql,args): captured.append((sql,args))
        async def fetchone(self): return UUID(BUYER),'source-buyer','01001','Sao Paulo','SP','10.00',[]
    class Conn:
        def cursor(self): return Cursor()
    @asynccontextmanager
    async def connection(): yield Conn()
    monkeypatch.setattr('app.routers.profiles.get_db_connection',connection)
    response=client.get('/api/v1/buyers/source-buyer/profile',headers=headers())
    assert response.status_code==200,response.text
    assert len(captured)==1 and captured[0][1]==('source-buyer',UUID(BUYER))
    assert response.json()['lifetime_spend']=='10.00'


def test_failed_pool_startup_closes_resources(monkeypatch):
    import asyncio
    from app import db
    state={}
    class FailingPool:
        def __init__(self,**kwargs): pass
        async def open(self,**kwargs):
            state['wait']=kwargs['wait']
            raise TimeoutError('Unavailable database')
        async def close(self): state['closed']=True
    monkeypatch.setattr(db,'AsyncConnectionPool',FailingPool)
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        with pytest.raises(TimeoutError): runner.run(db.init_db_pool())
    assert state=={'wait':True,'closed':True}
    assert db.pool is None
