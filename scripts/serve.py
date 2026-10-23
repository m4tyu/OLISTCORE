"""Windows-compatible local API launcher (psycopg requires a selector event loop)."""
import argparse
import asyncio
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import uvicorn

def loop_factory():
    return asyncio.SelectorEventLoop() if sys.platform=='win32' else asyncio.new_event_loop()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8000)
    args=parser.parse_args()
    uvicorn.run('app.main:app',host='127.0.0.1',port=args.port,loop='scripts.serve:loop_factory')
