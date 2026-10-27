"""Opt-in session-only temporary tables shadow real tables; persistent data is untouched."""
import os
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4
import pytest
import psycopg
from app.config import settings
from app.routers.analytics import SELLERS_SQL, COHORTS_SQL, bounds

pytestmark=pytest.mark.integration

@pytest.fixture
def analytics_db():
    if os.getenv('ANALYTICS_SQL_TESTS')!='1':pytest.skip('Set ANALYTICS_SQL_TESTS=1 for temporary-table PostgreSQL tests')
    with psycopg.connect(settings.database_url) as conn:
        conn.execute('CREATE TEMP TABLE orders(order_id uuid,user_id uuid,status text,purchase_timestamp timestamptz) ON COMMIT DROP')
        conn.execute('CREATE TEMP TABLE sellers(seller_id uuid,city text,state text) ON COMMIT DROP')
        conn.execute('CREATE TEMP TABLE order_items(order_id uuid,seller_id uuid,price numeric,freight_value numeric) ON COMMIT DROP')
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
        for seller,price,freight in lines:c.execute('INSERT INTO order_items VALUES(%s,%s,%s,%s)',(oid,seller,price,freight))
    add('2018-01-01T00:00:00Z','delivered',[(a,'10.10','.20'),(a,'5.00','.10'),(b,'2.00','.30')])
    add('2018-02-01T00:00:00Z','delivered',[(a,'900','0')])
    add('2018-01-31T23:59:59Z','canceled',[(a,'800','0')])
    add('2017-12-31T23:59:59Z','delivered',[(b,'700','0')])
    rows=c.execute(SELLERS_SQL,bounds(date(2018,1,1),date(2018,1,31))).fetchall()
    assert [(r[0],r[3],r[4],r[5]) for r in rows]==[(a,1,Decimal('15.10'),Decimal('.30')),(b,1,Decimal('2.00'),Decimal('.30'))]
