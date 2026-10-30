"""Reproducible before/after SQL benchmarks with exact output equivalence."""
import argparse,json,hashlib,math,sys
from datetime import date,datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import psycopg
from app.config import settings
from app.routers.analytics import bounds
ROOT=Path(__file__).resolve().parents[1]

def summarize(samples):
    return {'runs':len(samples),'p95_ms':sorted(samples)[math.ceil(.95*len(samples))-1],'min_ms':min(samples),'max_ms':max(samples)}

def benchmark(baseline_dir,output,runs=100,memory=16):
    if runs<20 or not 4<=memory<=32:raise ValueError('Use >=20 runs and a 4-32 MB session work_mem budget')
    queries={'overview':('dashboard_overview.sql',bounds(date(2018,1,1),date(2018,8,31))),'seller':('seller_analytics.sql',None)}
    report={'phase':'after','at_utc':datetime.now(timezone.utc).isoformat(),'work_mem':f'{memory}MB','runs':runs,'queries':{}}
    with psycopg.connect(settings.database_url,autocommit=True) as c:
        c.execute('SET default_transaction_read_only=on');c.execute("SET TIME ZONE 'UTC'");c.execute('SET statement_timeout=15000')
        c.execute("SELECT set_config('work_mem',%s,false)",(f'{memory}MB',))
        report['counts']={table:c.execute('SELECT count(*) FROM '+table).fetchone()[0] for table in ['orders','order_items','order_payments','sellers']}
        for name,(filename,args) in queries.items():
            sql=(ROOT/'queries'/filename).read_text(encoding='utf-8');old=(baseline_dir/(name+'-before.sql')).read_text(encoding='utf-8')
            before=sorted(c.execute(old,args).fetchall());after=sorted(c.execute(sql,args).fetchall())
            if before!=after:raise AssertionError(name+' changed baseline output')
            for _ in range(3):c.execute(sql,args).fetchall()
            samples=[];plans=[]
            for i in range(runs):
                plan=c.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+sql,args).fetchone()[0][0];samples.append(plan['Execution Time'])
                if i in [0,runs-1]:plans.append(plan)
                if (i+1)%25==0:print(json.dumps({'query':name,'completed':i+1}),flush=True)
            report['queries'][name]={**summarize(samples),'output_rows':len(after),'equivalence':'all rows equal before/after','sql_sha256':hashlib.sha256(sql.encode()).hexdigest(),'execution_ms':samples,'first_plan':plans[0],'last_plan':plans[-1]}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return {name:{k:v for k,v in result.items() if k in ['runs','p95_ms','equivalence','output_rows']} for name,result in report['queries'].items()}

def paired(baseline_dir,output,runs=100,memory=16):
    if runs<20 or not 4<=memory<=32:raise ValueError('Invalid benchmark limits')
    report={'method':'alternating before/after order per pair, three warmups per variant, SQL execution only',
            'at_utc':datetime.now(timezone.utc).isoformat(),'runs_per_variant':runs,'before_work_mem':'4MB','after_work_mem':f'{memory}MB','queries':{}}
    with psycopg.connect(settings.database_url,autocommit=True) as c:
        c.execute('SET default_transaction_read_only=on');c.execute("SET TIME ZONE 'UTC'");c.execute('SET statement_timeout=15000')
        report['counts']={table:c.execute('SELECT count(*) FROM '+table).fetchone()[0] for table in ['orders','order_items','order_payments','sellers']}
        for name,filename,args in [('overview','dashboard_overview.sql',bounds(date(2018,1,1),date(2018,8,31))),('seller','seller_analytics.sql',None)]:
            sqls={'before':(baseline_dir/(name+'-before.sql')).read_text(encoding='utf-8'),'after':(ROOT/'queries'/filename).read_text(encoding='utf-8')}
            old=sorted(c.execute(sqls['before'],args).fetchall());new=sorted(c.execute(sqls['after'],args).fetchall())
            if old!=new:raise AssertionError(name+' changed query output')
            samples={'before':[],'after':[]};plans={}
            for variant in ['before','after']:
                c.execute("SELECT set_config('work_mem',%s,false)",('4MB' if variant=='before' else f'{memory}MB',))
                for _ in range(3):c.execute(sqls[variant],args).fetchall()
            for i in range(runs):
                for variant in (['before','after'] if i%2==0 else ['after','before']):
                    c.execute("SELECT set_config('work_mem',%s,false)",('4MB' if variant=='before' else f'{memory}MB',))
                    plan=c.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+sqls[variant],args).fetchone()[0][0]
                    samples[variant].append(plan['Execution Time'])
                    if i==runs-1:plans[variant]=plan
                if (i+1)%25==0:print(json.dumps({'query':name,'paired_runs':i+1}),flush=True)
            report['queries'][name]={'equivalence':'all baseline rows equal','output_rows':len(new),**{variant:{**summarize(samples[variant]),'execution_ms':samples[variant],'last_plan':plans[variant],'sql_sha256':hashlib.sha256(sqls[variant].encode()).hexdigest()} for variant in samples}}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return {name:{variant:summarize(value[variant]['execution_ms']) for variant in ['before','after']} for name,value in report['queries'].items()}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline-dir',type=Path,default=ROOT/'docs/verification/2026-10-30/performance');p.add_argument('--output',type=Path,default=ROOT/'output/performance/after.json');p.add_argument('--runs',type=int,default=100);p.add_argument('--work-mem-mb',type=int,default=16);p.add_argument('--paired',action='store_true');a=p.parse_args()
    run=paired if a.paired else benchmark
    print(json.dumps(run(a.baseline_dir,a.output,a.runs,a.work_mem_mb),indent=2))
