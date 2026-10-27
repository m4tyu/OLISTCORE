"""Local frontend plus sanitized ingestion-report counts. No database or raw-record endpoint."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.quality_reports import list_reports

class PreviewHandler(SimpleHTTPRequestHandler):
    quality_root=Path(__file__).resolve().parents[1]/'data/quarantine'
    extensions_map={**SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}

    def do_GET(self):
        request=urlsplit(self.path)
        if request.path.startswith('/api/'):
            host=urlsplit('http://'+self.headers.get('Host',''))
            origin=self.headers.get('Origin')
            if host.hostname not in {'localhost','127.0.0.1','::1'}:
                self.send_error(403,'Local preview only'); return
            if origin:
                try:
                    parsed=urlsplit(origin)
                    valid_origin=parsed.scheme=='http' and parsed.hostname in {'localhost','127.0.0.1','::1'} and parsed.port==self.server.server_port
                except ValueError:
                    valid_origin=False
                if not valid_origin:
                    self.send_error(403,'Cross-origin access denied'); return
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

    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        super().end_headers()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=5173)
    args=parser.parse_args()
    directory=Path(__file__).resolve().parents[1]/'frontend'
    server=ThreadingHTTPServer(('127.0.0.1',args.port),partial(PreviewHandler,directory=str(directory)))
    print(f'OLISTCORE sample dashboard: http://127.0.0.1:{args.port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
