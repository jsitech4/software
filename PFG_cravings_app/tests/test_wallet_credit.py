"""Paystack Checkout integration checks use an isolated database and mocks."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_checkout_verification_and_manual_fallback():
    data_dir = tempfile.mkdtemp(prefix='pfg-cravings-paystack-test-')
    code = r'''
from fastapi.testclient import TestClient
from app.main import app
import app.main as main
from app.db import connect
from app.security import hash_secret, timestamp
from app.paystack import PaystackError

client = TestClient(app)
db = connect()
assert db.execute('SELECT 1 FROM schema_migrations WHERE version=12').fetchone()
db.execute('INSERT INTO admins(username,password_hash,created_at) VALUES(?,?,?)', ('pay-admin',hash_secret('VeryLongTestPassword!'),timestamp()))
db.close()
login = client.post('/api/admin/login', json={'username':'pay-admin','password':'VeryLongTestPassword!'})
assert login.status_code == 200
h = {'x-csrf-token': login.json()['csrf']}
staff=[]
for name,pin in [('Pay Staff','1111'),('Pending Staff','2222'),('Failed Staff','3333'),('Manual Staff','4444')]:
    staff.append(client.post('/api/admin/staff',headers=h,json={'full_name':name,'pin':pin}).json())
product=client.get('/api/public/bootstrap').json()['products'][0]
assert client.patch('/api/admin/products/'+str(product['id']),headers=h,json={'name':product['name'],'category_id':product['category_id'],'price_naira':'500.00','available':True}).status_code==200
assert client.post('/api/admin/sessions',headers=h,json={}).status_code==200
settings={'bank_name':'Demo Bank','account_name':'PFG Cravings','account_number':'0123456789','payment_instructions':'Use your order reference.','app_subtitle':'Order. Pay. Enjoy.','transfer_checkout_enabled':True,'advanced_payments_enabled':False,'wallet_enabled':False,'wallet_funding_enabled':False,'wallet_checkout_enabled':False,'credit_enabled':False,'credit_checkout_enabled':False,'payment_window_minutes':30,'paystack_checkout_enabled':True,'wallet_funding_approver_ids':[],'wallet_refund_approver_ids':[]}
assert client.put('/api/admin/settings',headers=h,json=settings).status_code==200
responses={}; calls={'verify':0}
main.paystack.initialize=lambda email,amount,reference,metadata:{'authorization_url':'https://checkout.example/'+reference,'access_code':'access'}
def verify(reference):
    calls['verify']+=1
    value=responses[reference]
    if isinstance(value,Exception): raise value
    return value
main.paystack.verify=verify
pins=['1111','2222','3333','4444']
def create(index,method='paystack'):
    person=staff[index]
    response=client.post('/api/public/orders',json={'staff_id':person['id'],'pin':pins[index],'items':[{'product_id':product['id'],'quantity':1}],'payment_method':method,'request_key':'checkout-order-'+str(index)})
    assert response.status_code==201,response.text
    return response.json()
def start(index,order):
    response=client.post('/api/public/orders/'+order['reference']+'/paystack/initialize',json={'staff_id':staff[index]['id'],'pin':pins[index],'email':'staff'+str(index)+'@example.test'})
    assert response.status_code==200,response.text
    return response.json()

paid=create(0); attempt=start(0,paid); ref=attempt['reference']
responses[ref]={'status':'success','reference':ref,'amount':50000,'currency':'NGN','channel':'bank_transfer'}
assert client.post('/api/public/orders/'+paid['reference']+'/paystack/verify',json={'staff_id':staff[0]['id'],'pin':pins[0]}).json()['status']=='paid'
assert client.post('/api/public/orders/'+paid['reference']+'/paystack/verify',json={'staff_id':staff[0]['id'],'pin':pins[0]}).json()['status']=='paid'
assert calls['verify']==1
record=next(x for x in client.get('/api/admin/orders',headers=h).json()['rows'] if x['reference']==paid['reference'])
assert record['payment_status']=='verified' and record['payment_source']=='paystack' and record['payment_attempt']['payment_channel']=='bank_transfer'

pending=create(1); attempt=start(1,pending); responses[attempt['reference']]={'status':'pending','reference':attempt['reference'],'amount':50000,'currency':'NGN','channel':'bank_transfer'}
assert client.post('/api/public/orders/'+pending['reference']+'/paystack/verify',json={'staff_id':staff[1]['id'],'pin':pins[1]}).json()['status']=='pending'
assert client.post('/api/admin/payment-attempts/'+attempt['reference']+'/recheck',headers=h).status_code==200

failed=create(2); attempt=start(2,failed); responses[attempt['reference']]={'status':'abandoned','reference':attempt['reference'],'amount':50000,'currency':'NGN','channel':'bank_transfer'}
assert client.post('/api/public/orders/'+failed['reference']+'/paystack/verify',json={'staff_id':staff[2]['id'],'pin':pins[2]}).json()['status']=='cancelled'
attempt=start(2,failed); responses[attempt['reference']]={'status':'success','reference':attempt['reference'],'amount':49999,'currency':'NGN','channel':'bank_transfer'}
assert client.post('/api/public/orders/'+failed['reference']+'/paystack/verify',json={'staff_id':staff[2]['id'],'pin':pins[2]}).status_code==409
attempt=start(2,failed); responses[attempt['reference']]={'status':'success','reference':'another-reference','amount':50000,'currency':'USD','channel':'card'}
assert client.post('/api/public/orders/'+failed['reference']+'/paystack/verify',json={'staff_id':staff[2]['id'],'pin':pins[2]}).status_code==409
attempt=start(2,failed); responses[attempt['reference']]=PaystackError('Paystack is temporarily unavailable.',True)
assert client.post('/api/public/orders/'+failed['reference']+'/paystack/verify',json={'staff_id':staff[2]['id'],'pin':pins[2]}).status_code==503
assert client.post('/api/public/orders/not-a-real-order/paystack/verify',json={'staff_id':staff[2]['id'],'pin':pins[2]}).status_code==404

manual=create(3,'transfer')
assert manual['payment_status']=='unpaid'
assert client.patch('/api/admin/orders/'+str(manual['id'])+'/payment',headers=h,json={'status':'verified'}).status_code==200
'''
    env = os.environ.copy()
    env.update({'PFG_DATA_DIR':data_dir,'PFG_ENV':'development','PFG_MDNS_ENABLED':'0','PFG_PAYSTACK_ENABLED':'1','PFG_PAYSTACK_SECRET_KEY':'sk_test_mock_only','PFG_PAYSTACK_MODE':'test'})
    result=subprocess.run([sys.executable,'-c',code],cwd=ROOT,env=env,capture_output=True,text=True)
    assert result.returncode==0,result.stderr or result.stdout
