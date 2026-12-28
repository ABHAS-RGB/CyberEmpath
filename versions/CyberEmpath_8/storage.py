"""Local SQLite storage. Only derived analysis is persisted, not raw uploads."""
import sqlite3, json, secrets, hashlib, hmac
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

DB = Path(__file__).resolve().parent / 'private_data' / 'workspace.sqlite3'

@contextmanager
def connection():
    DB.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def initialize():
    with connection() as c:
        c.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS datasets (id INTEGER PRIMARY KEY, created TEXT NOT NULL, analysis TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS inference (snapshot INTEGER PRIMARY KEY, result TEXT NOT NULL)')
        c.execute('INSERT OR IGNORE INTO settings VALUES (?,?)', ('secret', secrets.token_hex(32)))

def get(key):
    with connection() as c:
        row = c.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return row[0] if row else None

def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600000).hex()
    return salt + ':' + digest

def configure(password):
    if len(password) < 12 or len(password) > 256:
        raise ValueError('Use a password of 12–256 characters.')
    with connection() as c:
        c.execute('INSERT INTO settings VALUES (?,?)', ('password', password_hash(password)))

def check(password):
    saved = get('password')
    return bool(saved and len(password) <= 256 and hmac.compare_digest(saved, password_hash(password, saved.split(':')[0])))

def save(data):
    with connection() as c:
        cursor = c.execute('INSERT INTO datasets (created,analysis) VALUES (?,?)', (datetime.now(timezone.utc).isoformat(timespec='seconds'), json.dumps(data)))
        return cursor.lastrowid

def load(id):
    with connection() as c:
        row = c.execute('SELECT analysis FROM datasets WHERE id=?', (id,)).fetchone()
        return json.loads(row[0]) if row else None

def history():
    with connection() as c:
        rows = c.execute('SELECT * FROM datasets ORDER BY id DESC').fetchall()
        return [dict(id=r['id'], created=r['created'], **{k:d[k] for k in ('filename','count','dataset_type')}) for r in rows for d in [json.loads(r['analysis'])]]

def delete(id):
    with connection() as c:
        c.execute('DELETE FROM inference WHERE snapshot=?', (id,))
        c.execute('DELETE FROM datasets WHERE id=?', (id,))


def set_active(id):
    with connection() as c:
        c.execute('INSERT OR REPLACE INTO settings VALUES (?,?)', ('active_dataset', str(id) if id is not None else ''))

def active():
    value=get('active_dataset')
    return int(value) if value and value.isdigit() else None


def save_inference(id, result):
    with connection() as c:
        if id is not None and not c.execute('SELECT 1 FROM datasets WHERE id=?',(id,)).fetchone():
            raise ValueError('Active snapshot no longer exists.')
        c.execute('INSERT OR REPLACE INTO inference VALUES (?,?)',(id or 0,json.dumps(result,allow_nan=False)))

def load_inference(id, digest, dtype):
    with connection() as c:
        r=c.execute('SELECT result FROM inference WHERE snapshot=?',(id or 0,)).fetchone()
    d=json.loads(r[0]) if r else None
    return d if d and d['digest']==digest and d['dataset_type']==dtype else None

def clear_inference(id):
    with connection() as c:
        c.execute('DELETE FROM inference WHERE snapshot=?',(id or 0,))
