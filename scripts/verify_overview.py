"""Read-only independent Python reconciliation of the actual Overview snapshot."""
import argparse,asyncio,json,math,sys
from collections import Counter,defaultdict
from datetime import date,datetime,timezone
from pathlib import Path
from uuid import UUID
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import psycopg
from fastapi import Response
from app.config import settings
from app.db import init_db_pool,close_db_pool
from app.routers.analytics import overview,OVERVIEW_SQL,bounds,STATUSES
from scripts.serve import loop_factory
ROOT=Path(__file__).resolve().parents[1]

async def snapshot(start,end):
    await init_db_pool()
    try:return await overview(Response(),start,end,UUID(int=1))
    finally:await close_db_pool()

def reference(conn,start,end):
    orders={};categories=Counter();regions=Counter();amount=freight=0;monthly=defaultdict(lambda:{'gmvCents':0,'orders':set()})
    sql="""SELECT o.order_id,(o.purchase_timestamp AT TIME ZONE 'UTC')::date,o.status,i.price,i.freight_value,p.category_name,s.state
    FROM orders o LEFT JOIN order_items i USING(order_id) LEFT JOIN products p USING(product_id) LEFT JOIN sellers s USING(seller_id)
    WHERE o.purchase_timestamp >= %(start)s AND o.purchase_timestamp < %(stop)s"""
    for oid,day,status,price,shipping,category,state in conn.execute(sql,bounds(start,end)):
        orders[oid]=status
        if status in {'canceled','unavailable'}:continue
        month=day.strftime('%Y-%m');monthly[month]['orders'].add(oid)
        if price is not None:
            value=int(price*100);amount+=value;freight+=int(shipping*100);monthly[month]['gmvCents']+=value
            categories[(category or '').strip() or 'Uncategorized']+=value
            regions[(state or '').strip() or 'Unknown']+=value
    counts={key:0 for key in STATUSES};counts.update(Counter(orders.values()))
    eligible=sum(status not in {'canceled','unavailable'} for status in orders.values())
    return {'totalOrders':len(orders),'eligibleOrders':eligible,'gmvCents':amount,'freightCents':freight,
            'aovCents':amount/eligible if eligible else None,'cancellationRate':counts['canceled']/len(orders) if orders else None,
            'statusCounts':counts,'months':monthly,'categories':categories,'regions':regions}

def verify(start,end,runs):
    if runs<20:raise ValueError('Use at least 20 query measurements')
    with asyncio.Runner(loop_factory=loop_factory) as runner:data=runner.run(snapshot(start,end))
    with psycopg.connect(settings.database_url,autocommit=True) as conn:
        conn.execute("SELECT set_config('work_mem',%s,false)",(f'{settings.ANALYTICS_WORK_MEM_MB}MB',));conn.execute('SET default_transaction_read_only=on');conn.execute("SET TIME ZONE 'UTC'");conn.execute('SET statement_timeout=15000')
        ref=reference(conn,start,end)
        for field in ['totalOrders','eligibleOrders','gmvCents','freightCents','aovCents','cancellationRate','statusCounts']:assert data[field]==ref[field],field
        assert {r['name']:r['gmvCents'] for r in data['categories']}==dict(ref['categories'])
        assert {r['state']:r['gmvCents'] for r in data['regions']}==dict(ref['regions'])
        for month in data['months']:
            expected=ref['months'][month['month']]
            assert month['gmvCents']==expected['gmvCents'] and month['orderCount']==len(expected['orders'])
        assert sum(m['gmvCents'] for m in data['months'])==data['gmvCents']
        assert sum(m['orderCount'] for m in data['months'])==data['eligibleOrders']
        assert sum(s['gmvCents'] for s in data['sellers'])==data['gmvCents']
        if data['previous']:
            prior=data['previous'];old=reference(conn,date.fromisoformat(prior['start']),date.fromisoformat(prior['end']))
            for field in ['eligibleOrders','gmvCents','aovCents','cancellationRate']:assert prior[field]==old[field],field
        samples=[conn.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+OVERVIEW_SQL,bounds(start,end)).fetchone()[0][0]['Execution Time'] for _ in range(runs)]
    return {'verified_at':datetime.now(timezone.utc).isoformat(),'source':'actual_postgresql','start':str(start),'end':str(end),
            'reconciliation':'passed: all KPIs, status counts, monthly values, category/state amounts, seller GMV and previous-period KPIs matched independent Python calculations',
            'total_orders':data['totalOrders'],'eligible_orders':data['eligibleOrders'],'gmv_cents':data['gmvCents'],'aov_cents':data['aovCents'],
            'cancellation_rate':data['cancellationRate'],'categories':len(data['categories']),'seller_states':len(data['regions']),
            'previous':data['previous'],'sql_execution_only':{'work_mem_mb':settings.ANALYTICS_WORK_MEM_MB,'runs':runs,'p95_ms':sorted(samples)[math.ceil(.95*runs)-1],'min_ms':min(samples),'max_ms':max(samples)},
            'persistent_writes':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--start',type=date.fromisoformat,default=date(2018,1,1));p.add_argument('--end',type=date.fromisoformat,default=date(2018,8,31));p.add_argument('--runs',type=int,default=20);p.add_argument('--output',type=Path,default=ROOT/'output/overview-verification.json')
    a=p.parse_args();report=verify(a.start,a.end,a.runs);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
