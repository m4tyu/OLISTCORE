"""Read-only SQL/Python reconciliation and query benchmarks for live analytics."""
import argparse, asyncio, json, math, sys
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import psycopg
from fastapi import Response
from app.config import settings
from app.db import init_db_pool, close_db_pool
from app.routers.analytics import sellers, cohorts, SELLERS_SQL, COHORTS_SQL, bounds
from scripts.serve import loop_factory
ROOT=Path(__file__).resolve().parents[1]

async def snapshots(start,end):
    await init_db_pool()
    try:
        return (await sellers(Response(),start,end,UUID(int=1)),
                await cohorts(Response(),start,end,observation_end=None,horizon=12,analyst=UUID(int=1)))
    finally:await close_db_pool()

def verify(start,end,runs):
    if runs<20:raise ValueError('Use at least 20 measurements')
    with asyncio.Runner(loop_factory=loop_factory) as runner:
        seller_data,cohort_data=runner.run(snapshots(start,end))
    params=bounds(start,end);reference={};buyers={}
    cutoff=date.fromisoformat(cohort_data['observationEnd'])
    stop=datetime.combine(cutoff+timedelta(days=1),time.min,timezone.utc)
    with psycopg.connect(settings.database_url,autocommit=True) as conn:
        conn.execute('SET default_transaction_read_only=on')
        conn.execute("SELECT set_config('work_mem',%s,false)",(f'{settings.ANALYTICS_WORK_MEM_MB}MB',))
        conn.execute("SET TIME ZONE 'UTC'")
        conn.execute('SET statement_timeout=15000')
        records=conn.execute("SELECT i.seller_id,i.order_id,i.price,i.freight_value FROM orders o JOIN order_items i USING(order_id) WHERE o.purchase_timestamp >= %(start)s AND o.purchase_timestamp < %(stop)s AND o.status NOT IN ('canceled','unavailable')",params)
        for sid,oid,price,freight in records:
            value=reference.setdefault(str(sid),{'orders':set(),'gmv':0,'freight':0})
            value['orders'].add(oid);value['gmv']+=int(price*100);value['freight']+=int(freight*100)
        assert len(reference)==len(seller_data['sellers'])
        for row in seller_data['sellers']:
            ref=reference[row['id']]
            assert (row['orderCount'],row['gmvCents'],row['freightCents'])==(len(ref['orders']),ref['gmv'],ref['freight'])
        for buyer,day in conn.execute("SELECT user_id,(purchase_timestamp AT TIME ZONE 'UTC')::date FROM orders WHERE status NOT IN ('canceled','unavailable') AND purchase_timestamp < %s",(stop,)):
            entry=buyers.setdefault(buyer,{'first':day,'n':0,'months':set()})
            entry['first']=min(entry['first'],day);entry['n']+=1;entry['months'].add(day.strftime('%Y-%m'))
        groups={};repeat=0
        for entry in buyers.values():
            if not start<=entry['first']<=end:continue
            month=entry['first'].strftime('%Y-%m');group=groups.setdefault(month,{'size':0,'counts':[0]*12})
            group['size']+=1;repeat+=entry['n']>1
            for active in entry['months']:
                age=(int(active[:4])-int(month[:4]))*12+int(active[5:])-int(month[5:])
                if 0<=age<12:group['counts'][age]+=1
        assert sum(g['size'] for g in groups.values())==cohort_data['buyers']
        assert repeat==cohort_data['repeatBuyers']
        assert len(groups)==len(cohort_data['rows'])
        for row in cohort_data['rows']:
            ref=groups[row['month']];assert ref['size']==row['size']
            for cell in row['cells']:
                if cell['count'] is not None:assert cell['count']==ref['counts'][cell['age']]
        performance={}
        queries=[('dashboard_sellers_filtered',SELLERS_SQL,params),('dashboard_cohorts_filtered',COHORTS_SQL,{'start_date':start,'end_date':end,'stop_observation':stop,'horizon':12}),('legacy_seller_analytics_full_history',(ROOT/'queries/seller_analytics.sql').read_text(encoding='utf-8'),None)]
        for name,sql,args in queries:
            samples=[conn.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+sql,args).fetchone()[0][0]['Execution Time'] for _ in range(runs)]
            performance[name]={'runs':runs,'p95_ms':sorted(samples)[math.ceil(.95*runs)-1],'min_ms':min(samples),'max_ms':max(samples)}
    return {'verified_at':datetime.now(timezone.utc).isoformat(),'range':{'start':str(start),'end':str(end)},'source':'actual_postgresql','reconciliation':'passed: every seller and observed cohort cell matched independent Python aggregation','sellers':len(reference),'gmv_cents':seller_data['gmvCents'],'cohort_buyers':cohort_data['buyers'],'repeat_buyers':repeat,'observation_end':str(cutoff),'cohort_rows':len(groups),'coverage':seller_data['meta'],'performance':performance,'persistent_writes':False}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start',type=date.fromisoformat,default=date(2018,1,1))
    parser.add_argument('--end',type=date.fromisoformat,default=date(2018,8,31))
    parser.add_argument('--runs',type=int,default=20)
    parser.add_argument('--output',type=Path,default=ROOT/'output/analytics-verification.json')
    args=parser.parse_args();report=verify(args.start,args.end,args.runs)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
