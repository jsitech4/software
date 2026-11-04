"""Paystack Checkout can be configured from protected admin settings."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_admin_can_save_paystack_checkout_configuration_without_exposing_secret():
    data_dir = tempfile.mkdtemp(prefix="pfg-cravings-paystack-settings-")
    env = os.environ.copy()
    env.update({"PFG_DATA_DIR": data_dir, "PFG_ENV": "development", "PFG_MDNS_ENABLED": "0"})
    code = r'''
from fastapi.testclient import TestClient
from app.main import app
from app.db import connect
from app.security import hash_secret, timestamp

client = TestClient(app)
db = connect()
db.execute("INSERT INTO admins(username,password_hash,created_at) VALUES(?,?,?)", ("paystack-admin", hash_secret("VeryLongTestPassword!"), timestamp()))
db.close()
login = client.post("/api/admin/login", json={"username":"paystack-admin","password":"VeryLongTestPassword!"})
assert login.status_code == 200
headers = {"x-csrf-token": login.json()["csrf"]}
saved = client.put("/api/admin/settings", headers=headers, json={
    "paystack_mode":"test",
    "paystack_secret_key":"sk_test_admin_configured_key",
    "paystack_checkout_enabled":True,
})
assert saved.status_code == 200, saved.text
settings = client.get("/api/admin/settings", headers=headers)
assert settings.status_code == 200
payload = settings.json()
assert payload["paystack_mode"] == "test"
assert payload["paystack_secret_configured"] is True
assert "sk_test_admin_configured_key" not in settings.text
db = connect()
stored = db.execute("SELECT value FROM secure_settings WHERE key='paystack_secret_key'").fetchone()["value"]
assert stored.startswith("v1.") and "sk_test_admin_configured_key" not in stored
db.close()
'''
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout
