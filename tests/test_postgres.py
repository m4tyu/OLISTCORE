"""Integration checks. TEST_DATABASE_URL must name a disposable database."""
import os
from decimal import Decimal
from uuid import uuid4
import pytest
import psycopg
from psycopg.types.json import Jsonb
from olist_cleaner import prepare_data,load_data
from conftest import rewrite,TOKEN,PRODUCT,SELLER,ORDER
from scripts.migrate import migrate

pytestmark=pytest.mark.integration

@pytest.fixture(scope='module',autouse=True)
def migrated():
    dsn=os.getenv('TEST_DATABASE_URL')
    if not dsn: pytest.skip('Set TEST_DATABASE_URL to a disposable PostgreSQL database')
    migrate(dsn)
    migrate(dsn) # checksum/skip path must be idempotent

@pytest.fixture
def db():
    with psycopg.connect(os.environ['TEST_DATABASE_URL']) as conn:
        yield conn
        conn.rollback()

def seed(conn):
    user,seller,product=uuid4(),uuid4(),uuid4()
    conn.execute('INSERT INTO users(user_id,user_unique_id) VALUES (%s,%s)',(user,str(user)))
    conn.execute('INSERT INTO sellers(seller_id) VALUES (%s)',(seller,))
    conn.execute('INSERT INTO products(product_id) VALUES (%s)',(product,))
    return user,seller,product

def checkout(conn,user,seller,product,**overrides):
    items=[dict(order_item_id=1,product_id=str(product),seller_id=str(seller),price='10.10',freight_value='0.20')]
    payments=[dict(payment_sequential=1,payment_type='credit_card',payment_installments=3,payment_value='5.00'),
              dict(payment_sequential=2,payment_type='voucher',payment_installments=1,payment_value='5.30')]
    return conn.execute("CALL sp_place_order(%s,%s,now()+interval '1 day',%s,%s,NULL,NULL,NULL)",
        (user,uuid4(),Jsonb(overrides.get('items',items)),Jsonb(overrides.get('payments',payments)))).fetchone()

def test_split_payments_and_pending_liability(db):
    user,seller,product=seed(db)
    oid,total,status=checkout(db,user,seller,product)
    assert total==Decimal('10.30') and status=='COMMITTED'
    assert db.execute('SELECT count(*) FROM order_payments WHERE order_id=%s',(oid,)).fetchone()[0]==2
    assert db.execute('SELECT sum(amount) FROM order_liabilities WHERE order_id=%s',(oid,)).fetchone()[0]==total

def test_failure_of_second_item_is_atomic(db):
    user,seller,product=seed(db)
    before=db.execute('SELECT count(*) FROM orders').fetchone()[0]
    items=[dict(order_item_id=i,product_id=str(product if i==1 else uuid4()),seller_id=str(seller),price='5.15',freight_value='0') for i in (1,2)]
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        with db.transaction(): checkout(db,user,seller,product,items=items)
    assert db.execute('SELECT count(*) FROM orders').fetchone()[0]==before

@pytest.mark.parametrize('status',['created','approved','invoiced','processing'])
def test_cancel_audit_and_void_pending(db,status):
    user,seller,product=seed(db); oid,*_=checkout(db,user,seller,product)
    db.execute('UPDATE orders SET status=%s WHERE order_id=%s',(status,oid))
    db.execute('CALL sp_cancel_order(%s,%s,%s)',(oid,'Buyer requested cancellation',user))
    assert db.execute('SELECT status FROM orders WHERE order_id=%s',(oid,)).fetchone()[0]=='canceled'
    assert db.execute("SELECT count(*) FROM order_liabilities WHERE order_id=%s AND status='pending'",(oid,)).fetchone()[0]==0
    assert db.execute('SELECT count(*) FROM order_payments WHERE order_id=%s',(oid,)).fetchone()[0]==2
    event=db.execute('SELECT reason,actor_user_id,changed_at FROM order_status_events WHERE order_id=%s ORDER BY event_id DESC LIMIT 1',(oid,)).fetchone()
    assert event[0]=='Buyer requested cancellation' and event[1]==user and event[2] is not None

@pytest.mark.parametrize('status',['shipped','delivered','canceled','unavailable'])
def test_cancel_forbidden_states_have_contract_sqlstate(db,status):
    user,seller,product=seed(db); oid,*_=checkout(db,user,seller,product)
    db.execute('UPDATE orders SET status=%s WHERE order_id=%s',(status,oid))
    with pytest.raises(psycopg.errors.InvalidParameterValue):
        with db.transaction(): db.execute('CALL sp_cancel_order(%s,%s,%s)',(oid,'Reason',user))

def test_orders_cannot_be_hard_deleted(db):
    user,seller,product=seed(db); oid,*_=checkout(db,user,seller,product)
    with pytest.raises(psycopg.errors.InvalidParameterValue):
        with db.transaction(): db.execute('DELETE FROM orders WHERE order_id=%s',(oid,))

def test_database_money_precision_is_not_silently_rounded(db):
    user,seller,product=seed(db)
    items=[dict(order_item_id=1,product_id=str(product),seller_id=str(seller),price='10.101',freight_value='0.20')]
    with pytest.raises(psycopg.errors.InvalidParameterValue):
        with db.transaction(): checkout(db,user,seller,product,items=items)

def test_import_rerun_preserves_identity_and_counts(source_paths):
    dsn=os.environ['TEST_DATABASE_URL']
    # Derive SQLAlchemy URL from the provided test DSN, never a production default.
    from sqlalchemy.engine import URL
    values=psycopg.conninfo.conninfo_to_dict(dsn)
    uri=URL.create('postgresql+psycopg',username=values.get('user'),password=values.get('password'),host=values.get('host'),port=int(values.get('port',5432)),database=values.get('dbname'))
    source_id=str(uuid4())
    substitutions={old:str(uuid4()) for old in [TOKEN,PRODUCT,SELLER,ORDER]}
    for path in source_paths.values():
        def update(rows):
            for row in rows:
                for key,value in row.items(): row[key]=substitutions.get(value,value)
                if 'customer_unique_id' in row: row['customer_unique_id']=source_id
        rewrite(path,update)
    first=prepare_data(source_paths); inserted=load_data(first,uri)
    with psycopg.connect(dsn) as conn:
        original=conn.execute('SELECT user_id FROM users WHERE user_unique_id=%s',(source_id,)).fetchone()[0]
    assert inserted['orders']==1
    second=prepare_data(source_paths); again=load_data(second,uri)
    assert all(value==0 for value in again.values())
    with psycopg.connect(dsn) as conn:
        assert conn.execute('SELECT user_id FROM users WHERE user_unique_id=%s',(source_id,)).fetchone()[0]==original

def test_runtime_role_cannot_bypass_procedures(db):
    user,seller,product=seed(db)
    db.execute('SET LOCAL ROLE olist_app_role')
    oid,*_=checkout(db,user,seller,product)
    assert oid is not None
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with db.transaction(): db.execute('UPDATE order_payments SET payment_value=0 WHERE order_id=%s',(oid,))


def test_settled_liabilities_are_not_refunded(db):
    user,seller,product=seed(db); oid,*_=checkout(db,user,seller,product)
    db.execute("UPDATE order_liabilities SET status='settled' WHERE order_id=%s AND payment_sequential=1",(oid,))
    db.execute('CALL sp_cancel_order(%s,%s,%s)',(oid,'Requested',user))
    assert db.execute("SELECT status FROM order_liabilities WHERE order_id=%s ORDER BY payment_sequential",(oid,)).fetchall()==[('settled',),('voided',)]

def test_wrong_cancellation_actor_cannot_modify_order(db):
    user,seller,product=seed(db); oid,*_=checkout(db,user,seller,product)
    with pytest.raises(psycopg.errors.NoDataFound):
        with db.transaction(): db.execute('CALL sp_cancel_order(%s,%s,%s)',(oid,'Not owner',uuid4()))
    assert db.execute('SELECT status FROM orders WHERE order_id=%s',(oid,)).fetchone()[0]=='created'


def test_nonfinite_money_rejected_by_table_constraint(db):
    user,seller,product=seed(db); oid,*_=checkout(db,user,seller,product)
    with pytest.raises(psycopg.errors.CheckViolation):
        with db.transaction(): db.execute("UPDATE order_items SET price='NaN'::numeric WHERE order_id=%s",(oid,))

def test_ingestion_role_cannot_forge_audit(db):
    user,seller,product=seed(db); oid,*_=checkout(db,user,seller,product)
    db.execute('SET LOCAL ROLE olist_ingest_role')
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with db.transaction(): db.execute("INSERT INTO order_status_events(order_id,new_status) VALUES (%s,'delivered')",(oid,))


def test_real_http_checkout_profile_and_cancel(db,monkeypatch):
    import asyncio,jwt
    from datetime import datetime,timedelta,timezone
    from fastapi.testclient import TestClient
    from pydantic import SecretStr
    from app.main import app
    from app.config import settings
    user,seller,product=seed(db)
    db.commit() # the API owns a separate connection
    values=psycopg.conninfo.conninfo_to_dict(os.environ['TEST_DATABASE_URL'])
    for field,key in [('POSTGRES_HOST','host'),('POSTGRES_DB','dbname'),('POSTGRES_USER','user')]: monkeypatch.setattr(settings,field,values[key])
    monkeypatch.setattr(settings,'POSTGRES_PORT',int(values.get('port',5432)))
    monkeypatch.setattr(settings,'POSTGRES_PASSWORD',SecretStr(values['password']))
    monkeypatch.setattr(settings,'JWT_SECRET',SecretStr('integration-secret-'*3))
    def auth(subject):
        token=jwt.encode(dict(sub=str(subject),exp=datetime.now(timezone.utc)+timedelta(minutes=5),iss=settings.JWT_ISSUER,aud=settings.JWT_AUDIENCE),settings.JWT_SECRET.get_secret_value(),algorithm='HS256')
        return {'Authorization':'Bearer '+token}
    body=dict(user_id=str(user),customer_token=str(uuid4()),estimated_delivery_date='2026-10-30T00:00:00Z',
        items=[dict(order_item_id=1,product_id=str(product),seller_id=str(seller),price='10.10',freight_value='0.20')],
        payments=[dict(payment_sequential=1,payment_type='credit_card',payment_installments=1,payment_value='10.30')])
    with TestClient(app,backend_options={'loop_factory':asyncio.SelectorEventLoop}) as client:
        assert client.get('/ready').status_code==200
        response=client.post('/api/v1/orders/checkout',json=body,headers=auth(user))
        assert response.status_code==201,response.text
        oid=response.json()['order_id']
        profile=client.get(f'/api/v1/buyers/{user}/profile',headers=auth(user))
        assert profile.status_code==200 and profile.json()['lifetime_spend']=='10.30'
        assert client.post(f'/api/v1/orders/{oid}/cancel',json={'reason':'Buyer requested'},headers=auth(uuid4())).status_code==404
        response=client.post(f'/api/v1/orders/{oid}/cancel',json={'reason':'Buyer requested'},headers=auth(user))
        assert response.status_code==200,response.text
        assert client.post(f'/api/v1/orders/{oid}/cancel',json={'reason':'Again'},headers=auth(user)).status_code==400


def test_row_lock_and_no_dirty_reads():
    from psycopg import errors
    dsn=os.environ['TEST_DATABASE_URL']
    with psycopg.connect(dsn) as setup:
        user,seller,product=seed(setup)
        oid,*_=checkout(setup,user,seller,product)
    with psycopg.connect(dsn) as writer,psycopg.connect(dsn) as reader:
        writer.execute('CALL sp_cancel_order(%s,%s,%s)',(oid,'Concurrency test',user))
        assert reader.execute('SELECT status FROM orders WHERE order_id=%s',(oid,)).fetchone()[0]=='created'
        reader.execute("SET LOCAL lock_timeout='100ms'")
        with pytest.raises(errors.LockNotAvailable):
            with reader.transaction(): reader.execute('CALL sp_cancel_order(%s,%s,%s)',(oid,'Competing request',user))
        writer.commit()
        assert reader.execute('SELECT status FROM orders WHERE order_id=%s',(oid,)).fetchone()[0]=='canceled'
