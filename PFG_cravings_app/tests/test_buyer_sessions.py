"""Buyer session persistence without retaining staff PINs in the browser."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_buyer_session_survives_refresh_and_manual_logout():
    data_dir = tempfile.mkdtemp(prefix="pfg-cravings-buyer-session-")
    env = os.environ.copy()
    env.update({"PFG_DATA_DIR": data_dir, "PFG_ENV": "development", "PFG_MDNS_ENABLED": "0"})
    code = r'''
from fastapi.testclient import TestClient
from app.main import app
from app.db import connect
from app.security import hash_secret, pin_fingerprint, timestamp

client = TestClient(app)
db = connect()
now = timestamp()
db.execute("INSERT INTO staff(full_name,pin_hash,pin_fingerprint,active,created_at,updated_at) VALUES(?,?,?,?,?,?)", (
    "Refresh Buyer", hash_secret("0001"), pin_fingerprint("0001"), 1, now, now,
))
staff_id = db.execute("SELECT id FROM staff WHERE full_name='Refresh Buyer'").fetchone()["id"]
product_id = db.execute("SELECT id FROM products ORDER BY id LIMIT 1").fetchone()["id"]
db.execute("UPDATE products SET price_kobo=1000,available=1 WHERE id=?", (product_id,))
db.execute("INSERT INTO order_sessions(session_date,status,closes_at,notes,created_at) VALUES(?,?,?,?,?)", ("2026-01-01", "open", None, "", now))
db.close()

signed_in = client.post("/api/public/verify-identity", json={"staff_id": staff_id, "pin": "0001"})
assert signed_in.status_code == 200
cookie = signed_in.headers["set-cookie"].lower()
assert "httponly" in cookie
assert "max-age" not in cookie  # A browser-session cookie, not a 30-day login.

# A page refresh recreates client state, but the cookie restores the buyer.
assert client.get("/api/public/me").json() == {"staff_id": staff_id, "staff_name": "Refresh Buyer"}
assert client.post("/api/public/account-summary", json={"staff_id": staff_id}).status_code == 200
order = client.post("/api/public/orders", json={
    "staff_id": staff_id,
    "items": [{"product_id": product_id, "quantity": 1}],
    "request_key": "buyer-session-order-001",
})
assert order.status_code == 201, order.text

assert client.post("/api/public/logout").status_code == 200
assert client.get("/api/public/me").status_code == 401
'''
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout
