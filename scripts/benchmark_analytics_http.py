"""Benchmark actual authenticated loopback API requests without exposing the token."""
import argparse,json,math,os,sys,time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
from uuid import UUID
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.benchmark_analytics_sql import summarize

def benchmark(port,token,runs=100,concurrency=(1,4)):
    if not 1<=port<=65535 or runs<20 or any(n<1 or n>8 for n in concurrency):raise ValueError('Invalid benchmark limits')
    report={'at_utc':datetime.now(timezone.utc).isoformat(),'scope':'direct authenticated loopback FastAPI HTTP; includes DB pool/query, serialization and HTTP; excludes browser/proxy','runs_per_endpoint_per_level':runs,'results':{}}
    for endpoint in ['overview','sellers','cohorts']:
        url=f'http://127.0.0.1:{port}/api/v1/analytics/{endpoint}?start=2018-01-01&end=2018-08-31'
        def measure(_):
            start=time.perf_counter()
            try:
                with urlopen(Request(url,headers={'Authorization':'Bearer '+token}),timeout=30) as response:
                    body=json.load(response);status=response.status
                    if body.get('meta',{}).get('source')!='postgresql':raise ValueError('Invalid analytics source')
            except HTTPError as error:status=error.code
            except (URLError,TimeoutError,OSError):status=0
            return (time.perf_counter()-start)*1000,status
        for level in concurrency:
            for _ in range(3):
                if measure(0)[1]!=200:raise RuntimeError('Warmup failed: start the updated API and use an unexpired analyst token')
            start=time.perf_counter()
            with ThreadPoolExecutor(max_workers=level) as executor:values=list(executor.map(measure,range(runs)))
            elapsed=time.perf_counter()-start;samples=[v for v,status in values];statuses={str(code):sum(status==code for _,status in values) for code in set(status for _,status in values)}
            result={**summarize(samples),'concurrency':level,'status_counts':statuses,'requests_per_second':runs/elapsed}
            report['results'][endpoint+'_'+str(level)]=result
            print(json.dumps({'endpoint':endpoint,**result}),flush=True)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8000);p.add_argument('--runs',type=int,default=100);p.add_argument('--concurrency',type=int,nargs='+',default=[1,4]);p.add_argument('--mint-local-token',action='store_true',help='Trusted local development only; use the configured JWT secret');p.add_argument('--output',type=Path,default=Path('output/performance/http.json'));a=p.parse_args()
    token=os.getenv('ANALYST_BENCHMARK_TOKEN')
    if a.mint_local_token:
        import jwt
        from app.config import settings
        if not settings.JWT_SECRET:p.error('Authentication is not configured')
        token=jwt.encode({'sub':str(UUID(int=1)),'role':'analyst','iss':settings.JWT_ISSUER,'aud':settings.JWT_AUDIENCE,'exp':datetime.now(timezone.utc)+timedelta(minutes=30)},settings.JWT_SECRET.get_secret_value(),algorithm='HS256')
    if not token:p.error('Set ANALYST_BENCHMARK_TOKEN or use --mint-local-token for trusted local testing')
    report=benchmark(a.port,token,a.runs,tuple(a.concurrency));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    if any(result['status_counts']!={'200':a.runs} for result in report['results'].values()):raise SystemExit('Some requests failed; inspect status_counts in the report')
