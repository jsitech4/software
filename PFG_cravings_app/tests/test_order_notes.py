"""Order-note persistence, migration, retrieval, and PDF coverage."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_isolated(code):
    data_dir = tempfile.mkdtemp(prefix='pfg-cravings-order-notes-')
    env = os.environ.copy()
    env.update({'PFG_DATA_DIR': data_dir, 'PFG_ENV': 'development', 'PFG_MDNS_ENABLED': '0'})
    result = subprocess.run(
        [sys.executable, '-c', code], cwd=ROOT, env=env,
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr or result.stdout


def test_order_notes_flow_from_api_to_staff_pdf():
    run_isolated(r'''
from io import BytesIO
from fastapi.testclient import TestClient
from pypdf import PdfReader
from app.main import app
from app.db import connect
from app.reports import fetch_orders
from app.security import hash_secret, timestamp

client = TestClient(app)
db = connect()
db.execute('INSERT INTO admins(username,password_hash,created_at) VALUES(?,?,?)', ('notes-admin',hash_secret('VeryLongTestPassword!'),timestamp()))
db.close()
login = client.post('/api/admin/login', json={'username':'notes-admin','password':'VeryLongTestPassword!'})
assert login.status_code == 200, login.text
headers = {'x-csrf-token': login.json()['csrf']}
first = client.post('/api/admin/staff', headers=headers, json={'full_name':'Notes Staff','pin':'0001'}).json()
second = client.post('/api/admin/staff', headers=headers, json={'full_name':'No Note Staff','pin':'0002'}).json()
product = client.get('/api/public/bootstrap').json()['products'][0]
assert client.patch('/api/admin/products/'+str(product['id']), headers=headers, json={
    'name':product['name'], 'category_id':product['category_id'],
    'price_naira':'10.00', 'available':True,
}).status_code == 200
assert client.post('/api/admin/sessions', headers=headers, json={}).status_code == 200
initial_note = 'Cold & <sealed>' + chr(13) + chr(10) + 'No ice, please.'
created = client.post('/api/public/orders', json={
    'staff_id':first['id'], 'pin':'0001', 'items':[{'product_id':product['id'],'quantity':1}],
    'notes':initial_note, 'request_key':'notes-create-request-001',
})
assert created.status_code == 201, created.text
order = created.json()
without_note = client.post('/api/public/orders', json={
    'staff_id':second['id'], 'pin':'0002', 'items':[{'product_id':product['id'],'quantity':1}],
    'request_key':'notes-empty-request-002',
})
assert without_note.status_code == 201, without_note.text
db = connect()
assert db.execute('SELECT notes FROM orders WHERE id=?', (order['id'],)).fetchone()['notes'] == initial_note
db.close()
mine = client.post('/api/public/my-orders', json={'staff_id':first['id'],'pin':'0001'}).json()
assert mine[0]['notes'] == initial_note
updated_note = 'First line & <sealed>' + chr(10) + 'Second line: 50% sugar-free'
updated = client.post('/api/public/orders/update', json={
    'staff_id':first['id'], 'pin':'0001', 'reference':order['reference'],
    'items':[{'product_id':product['id'],'quantity':1}], 'notes':updated_note,
    'request_key':'notes-update-request-003',
})
assert updated.status_code == 200, updated.text
assert updated.json()['notes'] == updated_note
db = connect()
rows = fetch_orders(db)
by_reference = {row['reference']: row for row in rows}
assert by_reference[order['reference']]['notes'] == updated_note
assert by_reference[without_note.json()['reference']]['notes'] == ''
db.close()
pdf = client.get('/api/admin/reports/orders.pdf')
assert pdf.status_code == 200 and pdf.content.startswith(b'%PDF')
text = chr(10).join(page.extract_text() or '' for page in PdfReader(BytesIO(pdf.content)).pages)
assert 'Order note:' in text
assert 'First line & <sealed>' in text
assert 'Second line: 50% sugar-free' in text
assert text.count('Order note:') == 1
''')


def test_legacy_orders_schema_gains_notes_without_losing_orders():
    run_isolated(r"""
import sqlite3
from app.config import DB_FILE

db = sqlite3.connect(DB_FILE)
db.executescript('''
CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
CREATE TABLE admins (id INTEGER PRIMARY KEY,username TEXT NOT NULL UNIQUE,password_hash TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE staff (id INTEGER PRIMARY KEY,full_name TEXT NOT NULL,pin_hash TEXT NOT NULL,pin_fingerprint TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE order_sessions (id INTEGER PRIMARY KEY,session_date TEXT NOT NULL,status TEXT NOT NULL,closes_at TEXT,notes TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY,reference TEXT NOT NULL UNIQUE,session_id INTEGER NOT NULL,staff_id INTEGER NOT NULL,request_key TEXT NOT NULL UNIQUE,total_kobo INTEGER NOT NULL,payment_status TEXT NOT NULL,fulfilment_status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,verified_at TEXT,verified_by INTEGER);
''')
db.executemany('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)', [(version,'2026-01-01T00:00:00+00:00') for version in range(1,7)])
db.execute("INSERT INTO staff VALUES(1,'Legacy Staff','hash','fingerprint',1,'2026-01-01T00:00:00+00:00','2026-01-01T00:00:00+00:00')")
db.execute("INSERT INTO order_sessions VALUES(1,'2026-01-01','closed',NULL,'','2026-01-01T00:00:00+00:00')")
db.execute("INSERT INTO orders VALUES(1,'LEGACY-ORDER',1,1,'legacy-request',1000,'unpaid','submitted','2026-01-01T00:00:00+00:00','2026-01-01T00:00:00+00:00',NULL,NULL)")
db.commit(); db.close()

from app.db import connect, initialize
from app.reports import fetch_orders
initialize()
db = connect()
assert 'notes' in {row['name'] for row in db.execute('PRAGMA table_info(orders)')}
assert db.execute("SELECT reference,notes FROM orders WHERE id=1").fetchone()['reference'] == 'LEGACY-ORDER'
assert db.execute("SELECT notes FROM orders WHERE id=1").fetchone()['notes'] == ''
assert fetch_orders(db)[0]['notes'] == ''
assert db.execute('SELECT 1 FROM schema_migrations WHERE version=7').fetchone()
db.close()
""")
