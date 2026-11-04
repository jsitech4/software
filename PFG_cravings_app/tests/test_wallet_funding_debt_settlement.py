"""Confirmed wallet top-ups settle debt before creating wallet balance."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_confirmed_wallet_funding_pays_oldest_debt_then_credits_remainder():
    data_dir = tempfile.mkdtemp(prefix="pfg-cravings-wallet-settlement-")
    env = os.environ.copy()
    env.update({"PFG_DATA_DIR": data_dir, "PFG_ENV": "development", "PFG_MDNS_ENABLED": "0"})
    code = r'''
from fastapi.testclient import TestClient
from app.main import app
from app.db import connect
from app.security import hash_secret, timestamp

client = TestClient(app)
db = connect()
db.execute("INSERT INTO admins(username,password_hash,created_at) VALUES(?,?,?)", ("wallet-admin", hash_secret("VeryLongTestPassword!"), timestamp()))
db.close()
login = client.post("/api/admin/login", json={"username": "wallet-admin", "password": "VeryLongTestPassword!"})
assert login.status_code == 200
headers = {"x-csrf-token": login.json()["csrf"]}

staff = client.post("/api/admin/staff", headers=headers, json={"full_name": "Wallet Customer", "pin": "1234"}).json()
product = client.get("/api/public/bootstrap").json()["products"][0]
assert client.patch("/api/admin/products/" + str(product["id"]), headers=headers, json={
    "name": product["name"], "category_id": product["category_id"], "price_naira": "1500.00", "available": True,
}).status_code == 200
assert client.post("/api/admin/sessions", headers=headers, json={}).status_code == 200
settings = {
    "bank_name": "Demo Bank", "account_name": "PFG Cravings", "account_number": "0123456789",
    "payment_instructions": "Use the supplied reference.", "app_subtitle": "Order. Pay. Enjoy.",
    "transfer_checkout_enabled": True, "advanced_payments_enabled": True, "wallet_enabled": True,
    "wallet_funding_enabled": True, "wallet_checkout_enabled": True, "credit_enabled": False,
    "credit_checkout_enabled": False, "payment_window_minutes": 30, "paystack_checkout_enabled": False,
    "wallet_funding_approver_ids": [], "wallet_refund_approver_ids": [],
}
assert client.put("/api/admin/settings", headers=headers, json=settings).status_code == 200

for index, key in enumerate(("wallet-order-one", "wallet-order-two")):
    order = client.post("/api/public/orders", json={
        "staff_id": staff["id"], "pin": "1234", "items": [{"product_id": product["id"], "quantity": 1}],
        "payment_method": "transfer", "request_key": key,
    })
    assert order.status_code == 201, order.text
    if index == 0:
        assert client.post("/api/admin/sessions", headers=headers, json={}).status_code == 200

funding = client.post("/api/public/wallet/funding", json={
    "staff_id": staff["id"], "pin": "1234", "amount_naira": "5000", "request_key": "wallet-top-up-001",
})
assert funding.status_code == 200, funding.text

# An unconfirmed request is automatically declined when its deadline passes;
# it must not remain in the seller's confirmation queue.
expired = client.post("/api/public/wallet/funding", json={
    "staff_id": staff["id"], "pin": "1234", "amount_naira": "700", "request_key": "wallet-top-up-expired",
})
assert expired.status_code == 200, expired.text
db = connect()
db.execute("UPDATE wallet_funding_requests SET expires_at=? WHERE reference=?", ("2000-01-01T00:00:00+00:00", expired.json()["reference"]))
db.close()
assert client.post("/api/admin/wallet-funding/" + expired.json()["reference"] + "/confirm", headers=headers, json={}).status_code == 409
db = connect()
expired_row = db.execute("SELECT status,expired_at,note FROM wallet_funding_requests WHERE reference=?", (expired.json()["reference"],)).fetchone()
assert expired_row["status"] == "expired" and expired_row["expired_at"] and "Declined automatically" in expired_row["note"]
db.close()
wallets = client.get("/api/admin/wallets", headers=headers)
assert wallets.status_code == 200 and expired.json()["reference"] not in [row["reference"] for row in wallets.json()["pending_funding"]]
assert expired.json()["reference"] in [row["reference"] for row in wallets.json()["declined_funding"]]
db = connect()
db.execute("UPDATE wallet_funding_requests SET expired_at=? WHERE reference=?", ("2000-01-01T00:00:00+00:00", expired.json()["reference"]))
db.close()
wallets = client.get("/api/admin/wallets", headers=headers)
assert expired.json()["reference"] not in [row["reference"] for row in wallets.json()["declined_funding"]]

confirmed = client.post("/api/admin/wallet-funding/" + funding.json()["reference"] + "/confirm", headers=headers, json={})
assert confirmed.status_code == 200, confirmed.text
result = confirmed.json()
assert result["debt_applied_kobo"] == 300000
assert result["wallet_credited_kobo"] == 200000
assert result["wallet_balance_kobo"] == 200000
assert len(result["allocations"]) == 2

# An unavailable item can be refunded to the staff wallet without cancelling
# the order, but credits cannot exceed the order total.
listed_order = next(row for row in client.get("/api/admin/orders", headers=headers).json()["rows"] if row["id"] == order.json()["id"])
assert listed_order["wallet_refundable_kobo"] == 150000
refund = client.post("/api/admin/orders/" + str(order.json()["id"]) + "/unavailable-item-refund", headers=headers, json={
    "amount_naira": "200", "reason": "Unavailable item",
})
assert refund.status_code == 200, refund.text
assert refund.json()["refunded_kobo"] == 20000
assert refund.json()["wallet_balance_kobo"] == 220000
assert refund.json()["wallet_refundable_kobo"] == 130000
listed_order = next(row for row in client.get("/api/admin/orders", headers=headers).json()["rows"] if row["id"] == order.json()["id"])
assert listed_order["wallet_refundable_kobo"] == 130000
assert client.post("/api/admin/orders/" + str(order.json()["id"]) + "/unavailable-item-refund", headers=headers, json={
    "amount_naira": "1301", "reason": "Too much",
}).status_code == 422

account = client.post("/api/public/account-summary", json={"staff_id": staff["id"], "pin": "1234"})
assert account.status_code == 200
assert account.json()["outstanding_kobo"] == 0
assert account.json()["wallet_balance_kobo"] == 220000
'''
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr or result.stdout
