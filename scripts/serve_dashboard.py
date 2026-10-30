"""Local dashboard, sanitized ingestion reports and fixed analyst API proxy. No raw-record endpoint."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit, parse_qs, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.error import HTTPError, URLError

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.quality_reports import list_reports

class PreviewHandler(SimpleHTTPRequestHandler):
    quality_root=Path(__file__).resolve().parents[1]/'data/quarantine'
    api_port=8000
    extensions_map={**SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}

    def do_GET(self):
        request=urlsplit(self.path)
        if request.path.startswith('/api/'):
            try:
                host=urlsplit('http://'+self.headers.get('Host',''))
                local_host=host.hostname in {'localhost','127.0.0.1','::1'}
            except ValueError:
                local_host=False
            origin=self.headers.get('Origin')
            if not local_host:
                self.send_error(403,'Local preview only'); return
            if origin:
                try:
                    parsed=urlsplit(origin)
                    valid_origin=parsed.scheme=='http' and parsed.hostname in {'localhost','127.0.0.1','::1'} and parsed.port==self.server.server_port
                except ValueError:
                    valid_origin=False
                if not valid_origin:
                    self.send_error(403,'Cross-origin access denied'); return
            if request.path in {'/api/analytics/overview','/api/analytics/sellers','/api/analytics/cohorts'}:
                self.proxy_analytics(request);return
            if request.path!='/api/quality/runs':
                self.send_error(404);return
            try:
                payload=json.dumps(list_reports(self.quality_root)).encode('utf-8')
            except OSError:
                self.send_error(503,'Local ingestion reports are unavailable');return
            self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
            return
        super().do_GET()

    def proxy_analytics(self,request):
        """Fixed loopback routes only. Tokens are forwarded in headers, never logged or saved."""
        authorization=self.headers.get('Authorization','')
        if not authorization.startswith('Bearer ') or len(authorization)>4096:
            self.send_error(401,'Analyst bearer token required');return
        query=parse_qs(request.query,keep_blank_values=True)
        allowed={'start','end'} if not request.path.endswith('/cohorts') else {'start','end','observation_end','horizon'}
        if not set(query)<=allowed or any(len(v)!=1 for v in query.values()) or len(request.query)>512:
            self.send_error(422,'Invalid analytics filters');return
        target=f'http://127.0.0.1:{self.api_port}/api/v1/analytics/'+request.path.rsplit('/',1)[1]
        target+='?'+urlencode({k:v[0] for k,v in query.items()})
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs): return None
        try:
            with build_opener(ProxyHandler({}),NoRedirect()).open(Request(target,headers={'Authorization':authorization}),timeout=12) as upstream:
                payload=upstream.read(4_000_001)
                if len(payload)>4_000_000: raise ValueError('Oversized response')
                if json.loads(payload).get('meta',{}).get('source')!='postgresql': raise ValueError('Invalid source')
        except HTTPError as error:
            code=error.code if error.code in {401,403,422,429,503,504} else 503
            messages={401:'Analyst token is missing, invalid or expired',403:'This token does not grant analyst access',422:'Check the date range and observation cutoff'}
            self.send_error(code,messages.get(code,'Analytics API unavailable'));return
        except (URLError,OSError,ValueError,AttributeError):
            self.send_error(503,'Start or restart the local analytics API and try again');return
        self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)

    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        super().end_headers()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=5173)
    parser.add_argument('--api-port',type=int,default=8000,help='Loopback FastAPI port for analyst endpoints')
    args=parser.parse_args()
    if not 1<=args.api_port<=65535: parser.error('Invalid API port')
    PreviewHandler.api_port=args.api_port
    directory=Path(__file__).resolve().parents[1]/'frontend'
    server=ThreadingHTTPServer(('127.0.0.1',args.port),partial(PreviewHandler,directory=str(directory)))
    print(f'OLISTCORE dashboard: http://127.0.0.1:{args.port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
