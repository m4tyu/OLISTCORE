"""Opt-in session-only temporary tables shadow real tables; persistent data is untouched."""
import os
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4
import pytest
import psycopg
from app.config import settings
from app.routers.analytics import SELLERS_SQL, COHORTS_SQL, OVERVIEW_SQL, OVERVIEW_KPI_SQL, overview_rows, bounds

pytestmark=pytest.mark.integration

@pytest.fixture
def analytics_db():
    if os.getenv('ANALYTICS_SQL_TESTS')!='1':pytest.skip('Set ANALYTICS_SQL_TESTS=1 for temporary-table PostgreSQL tests')
    with psycopg.connect(settings.database_url) as conn:
        conn.execute('CREATE TEMP TABLE orders(order_id uuid,user_id uuid,status text,purchase_timestamp timestamptz) ON COMMIT DROP')
        conn.execute('CREATE TEMP TABLE sellers(seller_id uuid,city text,state text) ON COMMIT DROP')
        conn.execute('CREATE TEMP TABLE order_items(order_id uuid,seller_id uuid,price numeric,freight_value numeric,product_id uuid) ON COMMIT DROP')
        conn.execute('CREATE TEMP TABLE products(product_id uuid,category_name text) ON COMMIT DROP')
        conn.execute('CREATE TEMP TABLE order_payments(order_id uuid,payment_sequential int,payment_value numeric) ON COMMIT DROP')
        conn.execute('SET LOCAL search_path=pg_temp,public')
        yield conn
        conn.rollback()

def test_sql_keeps_canonical_history_deduplicates_months_and_excludes_future(analytics_db):
    c=analytics_db;a,b,d=uuid4(),uuid4(),uuid4()
    events=[(a,'2017-12-01','delivered'),(a,'2018-01-01','delivered'),(b,'2018-01-02','canceled'),(b,'2018-01-10','delivered'),(b,'2018-01-20','delivered'),(b,'2018-02-01','delivered'),(d,'2018-01-31','delivered'),(d,'2018-02-01','unavailable'),(d,'2026-01-01','delivered')]
    for buyer,day,status in events:
        c.execute('INSERT INTO orders VALUES(%s,%s,%s,%s)',(uuid4(),buyer,status,day+'T00:00:00Z'))
    rows=c.execute(COHORTS_SQL,{'start_date':date(2018,1,1),'end_date':date(2018,2,28),'stop_observation':datetime(2018,3,1,tzinfo=timezone.utc),'horizon':12}).fetchall()
    assert rows==[(date(2018,1,1),2,1,date(2018,1,1),2),(date(2018,1,1),2,1,date(2018,2,1),1)]

def test_sql_multi_item_multi_seller_money_and_utc_boundaries(analytics_db):
    c=analytics_db;a,b=uuid4(),uuid4();buyer=uuid4()
    for seller in (a,b):c.execute("INSERT INTO sellers VALUES(%s,'City','SP')",(seller,))
    def add(day,status,lines):
        oid=uuid4();c.execute('INSERT INTO orders VALUES(%s,%s,%s,%s)',(oid,buyer,status,day))
        for seller,price,freight in lines:c.execute('INSERT INTO order_items(order_id,seller_id,price,freight_value) VALUES(%s,%s,%s,%s)',(oid,seller,price,freight))
    add('2018-01-01T00:00:00Z','delivered',[(a,'10.10','.20'),(a,'5.00','.10'),(b,'2.00','.30')])
    add('2018-02-01T00:00:00Z','delivered',[(a,'900','0')])
    add('2018-01-31T23:59:59Z','canceled',[(a,'800','0')])
    add('2017-12-31T23:59:59Z','delivered',[(b,'700','0')])
    rows=c.execute(SELLERS_SQL,bounds(date(2018,1,1),date(2018,1,31))).fetchall()
    assert [(r[0],r[3],r[4],r[5]) for r in rows]==[(a,1,Decimal('15.10'),Decimal('.30')),(b,1,Decimal('2.00'),Decimal('.30'))]


def test_overview_sql_counts_orders_once_and_reconciles_every_breakdown(analytics_db):
    c=analytics_db;buyer=uuid4();a,b=uuid4(),uuid4();product=uuid4()
    c.execute("INSERT INTO sellers VALUES(%s,'City','SP'),(%s,'City','RJ')",(a,b))
    c.execute("INSERT INTO products VALUES(%s,'books')",(product,))
    def add(day,status,lines):
        oid=uuid4();c.execute('INSERT INTO orders VALUES(%s,%s,%s,%s)',(oid,buyer,status,day))
        for seller,price,category in lines:
            c.execute('INSERT INTO order_items VALUES(%s,%s,%s,0.10,%s)',(oid,seller,price,category))
    add('2018-01-01T00:00:00Z','delivered',[(a,'10.10',product),(a,'5.00',product),(b,'2.00',None)])
    add('2018-01-31T23:59:59Z','canceled',[(a,'800',product)])
    add('2018-01-20T00:00:00Z','unavailable',[(b,'700',product)])
    add('2018-03-01T00:00:00Z','delivered',[(a,'900',product)])
    add('2017-12-31T23:59:59Z','delivered',[(b,'600',product)])
    add('2018-01-20T00:00:00Z','created',[]) # eligible order without items still counts once
    result=overview_rows(c.execute(OVERVIEW_SQL,bounds(date(2018,1,1),date(2018,2,28))).fetchall())
    assert result['totalOrders']==4 and result['eligibleOrders']==2
    assert result['gmvCents']==1710 and result['freightCents']==30 and result['aovCents']==855
    assert result['cancellationRate']==0.25
    assert result['months']==[{'month':'2018-01','orderCount':2,'gmvCents':1710},{'month':'2018-02','orderCount':0,'gmvCents':0}]
    assert result['categories']==[{'name':'books','gmvCents':1510},{'name':'Uncategorized','gmvCents':200}]
    assert result['regions']==[{'state':'SP','gmvCents':1510},{'state':'RJ','gmvCents':200}]
    assert c.execute(OVERVIEW_KPI_SQL,bounds(date(2018,1,1),date(2018,2,28))).fetchone()==(4,2,1,Decimal('17.10'))
    empty=overview_rows(c.execute(OVERVIEW_SQL,bounds(date(2019,1,1),date(2019,1,31))).fetchall())
    assert empty['totalOrders']==0 and empty['aovCents'] is None and empty['cancellationRate'] is None


def test_analytics_memory_budget_is_transaction_local():
    if os.getenv('ANALYTICS_SQL_TESTS')!='1':pytest.skip('Set ANALYTICS_SQL_TESTS=1')
    with psycopg.connect(settings.database_url,autocommit=True) as c:
        original=c.execute("SHOW work_mem").fetchone()[0]
        with c.transaction():
            c.execute('SET TRANSACTION READ ONLY')
            c.execute("SELECT set_config('work_mem',%s,true)",(f'{settings.ANALYTICS_WORK_MEM_MB}MB',))
            assert c.execute('SHOW work_mem').fetchone()[0]==f'{settings.ANALYTICS_WORK_MEM_MB}MB'
        assert c.execute('SHOW work_mem').fetchone()[0]==original


def test_full_history_seller_stream_deduplicates_split_payments_and_items(analytics_db):
    from pathlib import Path
    c=analytics_db;a,b=uuid4(),uuid4();buyer=uuid4()
    for sid in (a,b):c.execute("INSERT INTO sellers VALUES(%s,'City','SP')",(sid,))
    def add(status,paid,lines):
        oid=uuid4();c.execute("INSERT INTO orders VALUES(%s,%s,%s,'2018-01-01T00:00:00Z')",(oid,buyer,status))
        for sid,price in lines:c.execute('INSERT INTO order_items(order_id,seller_id,price,freight_value) VALUES(%s,%s,%s,0.10)',(oid,sid,price))
        if paid:
            c.execute('INSERT INTO order_payments VALUES(%s,1,5),(%s,2,12.40)',(oid,oid))
    add('delivered',True,[(a,'10.10'),(a,'5.00'),(b,'2.00')])
    add('delivered',False,[(a,'900')])
    add('canceled',True,[(b,'800')])
    sql=(Path(__file__).resolve().parents[1]/'queries/seller_analytics.sql').read_text(encoding='utf-8')
    rows=c.execute(sql).fetchall();result={row[1]:(row[3],row[4],row[5]) for row in rows}
    assert result=={a:(1,Decimal('15.10'),Decimal('0.20')),b:(1,Decimal('2.00'),Decimal('0.10'))}
