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
