"""Optional REAL PostgreSQL smoke test. Uses a fresh isolated schema, drops it afterward.
Run from Windows with cloud dependencies installed: python test_neon.py
Never print or paste the URL into chat, command history, or a source file.
"""
from getpass import getpass
from contextlib import contextmanager
from unittest.mock import patch
import secrets
import certifi
import psycopg
from psycopg import sql
import storage

def main():
    url=getpass('Paste the current Neon connection string (hidden): ').strip()
    schema='ce_test_'+secrets.token_hex(8)
    def connect():
        return psycopg.connect(url,sslmode='verify-full',sslrootcert=certifi.where(),connect_timeout=10,prepare_threshold=None)
    @contextmanager
    def scoped_connection():
        with connect() as conn:
            conn.execute(sql.SQL('SET LOCAL search_path TO {}').format(sql.Identifier(schema)))
            yield storage.Connection(conn)
    with connect() as conn:
        conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    try:
        with patch.object(storage,'CLOUD',True),patch.object(storage,'connection',scoped_connection):
            storage.initialize(); storage.initialize()
            d={'filename':'fictional.csv','count':140,'dataset_type':'Synthetic demo','sha256':'test-only'}
            id=storage.save(d); storage.set_active(id)
            assert storage.active()==id and storage.load(id)==d and storage.history()[0]['count']==140
            r={'digest':'test-only','dataset_type':'Synthetic demo','revision':'a'}
            storage.save_inference(id,r); assert storage.load_inference(id,'test-only','Synthetic demo')==r
            r['revision']='b'; storage.save_inference(id,r); assert storage.load_inference(id,'test-only','Synthetic demo')==r
            assert [storage.reserve_login(100) for _ in range(6)]==[True]*5+[False]
            assert storage.reserve_login(400); storage.clear_login(); storage.delete(id)
            assert storage.load(id) is None and storage.active() is None and storage.load_inference(id,'test-only','Synthetic demo') is None
        print('PASS: PostgreSQL schema, identity, JSON history, login throttle, inference upsert and deletion.')
    finally:
        with connect() as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
if __name__=='__main__':
    try: main()
    except Exception:
        print('FAIL: Neon test did not complete. Check connection string, dependencies, schema permissions and connectivity. No credentials printed.')
        raise SystemExit(1)
