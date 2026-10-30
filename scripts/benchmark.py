"""Record repeated execution plans; no synthetic >3-second baseline is asserted."""
import argparse,json,math,os
from pathlib import Path
import psycopg
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[1]

def benchmark(dsn,source_id,runs=100,work_mem_mb=16):
    if runs<20: raise ValueError('Use at least 20 measurements')
    if not 4<=work_mem_mb<=32: raise ValueError('work_mem must be 4-32 MB')
    result={'work_mem':f'{work_mem_mb}MB'}
    with psycopg.connect(dsn,autocommit=True) as conn:
        conn.execute('SET default_transaction_read_only=on')
        conn.execute('SET statement_timeout=30000')
        conn.execute("SELECT set_config('work_mem',%s,false)",(f'{work_mem_mb}MB',))
        result['server']=conn.execute('SELECT version()').fetchone()[0]
        result['counts']={table:conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in ['users','orders','order_items','order_payments','sellers']}
        for name,args in [('customer_profile',(source_id,)),('seller_analytics',None)]:
            query=(ROOT/'queries'/f'{name}.sql').read_text()
            samples=[]; plans=[]
            for _ in range(runs):
                plan=conn.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+query,args).fetchone()[0][0]
                samples.append(plan['Execution Time']); plans.append(plan)
            result[name]={'runs':runs,'p95_ms':sorted(samples)[math.ceil(.95*runs)-1],
                'min_ms':min(samples),'max_ms':max(samples),'execution_ms':samples,
                'first_plan':plans[0],'last_plan':plans[-1]}
    return result

if __name__=='__main__':
    load_dotenv(ROOT/'.env')
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--source-id',required=True)
    p.add_argument('--runs',type=int,default=100); p.add_argument('--work-mem-mb',type=int,default=16); p.add_argument('--output',type=Path,default=ROOT/'output/benchmarks/current.json')
    a=p.parse_args(); dsn=os.environ.get('BENCHMARK_DATABASE_URL')
    if not dsn: p.error('Set BENCHMARK_DATABASE_URL')
    report=benchmark(dsn,a.source_id,a.runs,a.work_mem_mb)
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(report,indent=2))
    print(json.dumps({name:{k:v for k,v in data.items() if k in ('runs','p95_ms','min_ms','max_ms')} for name,data in report.items() if isinstance(data,dict) and 'p95_ms' in data},indent=2))
