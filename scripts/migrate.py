"""Run forward SQL migrations with checksums and an advisory lock.
Legacy deployments must use --adopt-existing once after verifying 001/002 match their schema.
"""
import argparse
import hashlib
from pathlib import Path
import psycopg
from dotenv import load_dotenv
import os

ROOT = Path(__file__).resolve().parents[1]

def migrate(dsn, adopt_existing=False):
    with psycopg.connect(dsn) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(67462026)")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(name text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())")
        for path in sorted((ROOT / 'migrations').glob('*.sql')):
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            previous = conn.execute('SELECT checksum FROM schema_migrations WHERE name=%s', (path.name,)).fetchone()
            if previous:
                if previous[0] != checksum: raise RuntimeError(f'Applied migration changed: {path.name}')
                continue
            adopting = adopt_existing and path.name in ('001_init_schema.sql','002_stored_procedures.sql')
            if not adopting: conn.execute(path.read_text(encoding='utf-8'))
            conn.execute('INSERT INTO schema_migrations(name,checksum) VALUES (%s,%s)', (path.name,checksum))
            print(('Adopted ' if adopting else 'Applied ') + path.name)

if __name__ == '__main__':
    load_dotenv(ROOT / '.env')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adopt-existing', action='store_true')
    args = parser.parse_args()
    dsn = os.environ.get('ADMIN_DATABASE_URL')
    if not dsn: parser.error('Set ADMIN_DATABASE_URL to a migration-owner connection string')
    migrate(dsn,args.adopt_existing)
