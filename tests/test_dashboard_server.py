"""Preview-serving contract: no database, no repository secrets exposed."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import pytest
from scripts.serve_dashboard import PreviewHandler

@pytest.fixture
def preview_url(tmp_path,monkeypatch):
    monkeypatch.setattr(PreviewHandler,"quality_root",tmp_path)
    frontend=Path(__file__).resolve().parents[1]/'frontend'
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(PreviewHandler,directory=str(frontend)))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try: yield f'http://127.0.0.1:{server.server_port}'
    finally: server.shutdown();server.server_close();thread.join(timeout=5)

def test_dashboard_assets_load_with_correct_mime_and_no_cache(preview_url):
    for path,mime in [('/','text/html'),('/reference-theme.css','text/css'),('/app.js','text/javascript'),('/analytics.mjs','text/javascript'),('/fixtures/sample-orders.json','application/json')]:
        with urlopen(preview_url+path,timeout=5) as response:
            assert response.status==200
            assert mime in response.headers['Content-Type']
            assert response.headers['Cache-Control']=='no-store'
            assert response.headers['X-Content-Type-Options']=='nosniff'

@pytest.mark.parametrize('path',['/.env','/../.env','/%2e%2e/.env','/olist_cleaner.py'])
def test_server_does_not_serve_project_secrets_or_backend(preview_url,path):
    with pytest.raises(HTTPError) as error: urlopen(preview_url+path,timeout=5)
    assert error.value.code==404


def test_quality_endpoint_returns_actual_source_and_never_fake_fallback(preview_url):
    import json
    with urlopen(preview_url+'/api/quality/runs',timeout=5) as response:
        assert json.load(response)=={'source':'actual_local_ingestion_reports','runs':[],'skipped_reports':0}

@pytest.mark.parametrize('headers',[
    {'Host':'untrusted.example'},
    {'Origin':'https://untrusted.example'},
    {'Origin':'http://127.0.0.1:bad'},
    {'Origin':'http://127.0.0.1:1'},
])
def test_quality_endpoint_rejects_remote_host_or_origin(preview_url,headers):
    with pytest.raises(HTTPError) as error:
        urlopen(Request(preview_url+'/api/quality/runs',headers=headers),timeout=5)
    assert error.value.code==403

def test_quality_endpoint_accepts_same_origin(preview_url):
    with urlopen(Request(preview_url+'/api/quality/runs',headers={'Origin':preview_url}),timeout=5) as response:
        assert response.status==200

@pytest.mark.parametrize('path',['/api/quality/raw','/data/quarantine/summary.json'])
def test_raw_report_routes_are_unavailable(preview_url,path):
    with pytest.raises(HTTPError) as error: urlopen(preview_url+path,timeout=5)
    assert error.value.code==404


@pytest.fixture
def analytics_upstream(monkeypatch):
    import json
    from http.server import BaseHTTPRequestHandler
    captured={}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            captured['path']=self.path;captured['authorization']=self.headers.get('Authorization')
            body=json.dumps({'meta':{'source':'postgresql'},'sellers':[],'gmvCents':0}).encode()
            self.send_response(200);self.end_headers();self.wfile.write(body)
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    monkeypatch.setattr(PreviewHandler,'api_port',server.server_port)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:yield captured
    finally:server.shutdown();server.server_close();thread.join(timeout=5)

@pytest.mark.parametrize('endpoint',['overview','sellers'])
def test_analytics_proxy_forwards_only_fixed_route_query_and_header(preview_url,analytics_upstream,endpoint):
    import json
    request=Request(preview_url+f'/api/analytics/{endpoint}?start=2018-01-01&end=2018-08-31',headers={'Authorization':'Bearer local-test-token'})
    with urlopen(request,timeout=5) as response:
        assert json.load(response)['meta']['source']=='postgresql'
        assert response.headers['Cache-Control']=='no-store'
    assert analytics_upstream=={'path':f'/api/v1/analytics/{endpoint}?start=2018-01-01&end=2018-08-31','authorization':'Bearer local-test-token'}

@pytest.mark.parametrize('path,headers,code',[
    ('/api/analytics/sellers',{},401),
    ('/api/analytics/sellers?url=http://example.com',{'Authorization':'Bearer test'},422),
    ('/api/analytics/sellers?start=a&start=b',{'Authorization':'Bearer test'},422),
    ('/api/analytics/orders',{'Authorization':'Bearer test'},404),
    ('/api/analytics/cohorts',{'Authorization':'Bearer test','Origin':'https://example.com'},403),
])
def test_analytics_proxy_rejects_missing_auth_arbitrary_routes_and_origins(preview_url,path,headers,code):
    with pytest.raises(HTTPError) as error:urlopen(Request(preview_url+path,headers=headers),timeout=5)
    assert error.value.code==code
