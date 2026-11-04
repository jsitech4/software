"""PFG Cravings - lightweight LAN ordering server."""
import os
import re
import json
import asyncio
import sqlite3
import secrets
import hashlib
import hmac
import logging
from contextlib import asynccontextmanager,suppress
from urllib.parse import quote
from urllib.request import Request as UrlRequest,urlopen
from urllib.error import HTTPError,URLError
from datetime import datetime,timezone,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path
from typing import Optional
from fastapi import FastAPI,HTTPException,Depends,Request,Response,UploadFile,File
from fastapi.responses import FileResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field
from app.db import connect,initialize,SEED,audit,get_open_session,current_session,lagos_date
from app.security import hash_secret,verify_secret,pin_fingerprint,secure_token,token_digest,pin_throttle,admin_throttle,timestamp,encrypt_server_secret,decrypt_server_secret
from app.config import ROOT,SECURE_COOKIES,PUBLIC_ORIGIN,CORS_ORIGINS,MDNS_ENABLED,PRODUCT_IMAGE_DIR,PAYSTACK_SECRET_KEY,PAYSTACK_MODE,PAYSTACK_VERIFY_INTERVAL_SECONDS,PAYSTACK_MAX_VERIFY_CHECKS
from app.mdns import MdnsAlias
from app import paystack

mdns_alias=MdnsAlias()
@asynccontextmanager
async def lifespan(_app):
    expiry_task=asyncio.create_task(wallet_funding_expiry_worker())
    if MDNS_ENABLED:
        try: mdns_alias.start()
        except Exception: logging.getLogger(__name__).warning('Could not start the local mDNS alias.',exc_info=True)
    try:
        yield
    finally:
        expiry_task.cancel()
        with suppress(asyncio.CancelledError):
            await expiry_task
        mdns_alias.stop()

initialize()
app=FastAPI(title='PFG Cravings',docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
if CORS_ORIGINS:
    # Browser clients normally use the same origin.  Cross-origin access is
    # opt-in and restricted to an explicit allowlist; never use a wildcard with
    # credentialed administrator cookies.
    app.add_middleware(CORSMiddleware,allow_origins=list(CORS_ORIGINS),allow_credentials=True,
        allow_methods=['GET','POST','PUT','PATCH','DELETE','OPTIONS'],allow_headers=['Content-Type','X-CSRF-Token'],max_age=600)
ASSETS=ROOT/'web'/'assets'
app.mount('/assets',StaticFiles(directory=ASSETS),name='assets')
app.mount('/product-images',StaticFiles(directory=PRODUCT_IMAGE_DIR),name='product-images')

@app.middleware('http')
async def response_protection(request:Request,call_next):
    is_provider_webhook=request.url.path=='/api/payments/paystack/webhook'
    if request.url.path.startswith('/api/') and not is_provider_webhook and request.method not in ('GET','HEAD','OPTIONS') and PUBLIC_ORIGIN:
        origin=request.headers.get('origin','').rstrip('/')
        if origin!=PUBLIC_ORIGIN:
            return Response('Origin not permitted',status_code=403)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='same-origin'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=()'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control']='no-store'
    if SECURE_COOKIES:
        response.headers['Strict-Transport-Security']='max-age=31536000; includeSubDomains'
    return response

def get_db():
    db=connect()
    try:yield db
    finally:db.close()

def rowdict(row): return dict(row) if row else None

def require_admin(request:Request):
    token=request.cookies.get('pfg_admin','')
    if not token:raise HTTPException(401,'Please sign in as administrator.')
    db=connect()
    try:
        session=db.execute('SELECT s.*,a.username FROM admin_sessions s JOIN admins a ON a.id=s.admin_id WHERE token_hash=? AND expires_at>?',(token_digest(token),timestamp())).fetchone()
        if not session:raise HTTPException(401,'Administrator session has expired.')
        if request.method not in ('GET','HEAD') and request.headers.get('x-csrf-token')!=session['csrf']:
            raise HTTPException(403,'Security token missing or invalid. Refresh and try again.')
        return {'id':session['admin_id'],'username':session['username'],'csrf':session['csrf']}
    finally:db.close()

def require_buyer(request:Request):
    """Return the staff member authenticated by the browser's buyer cookie."""
    token=request.cookies.get('pfg_buyer','')
    if not token:raise HTTPException(401,'Please sign in to continue.')
    db=connect()
    try:
        session=db.execute('''SELECT s.id,s.full_name FROM buyer_sessions bs
            JOIN staff s ON s.id=bs.staff_id
            WHERE bs.token_hash=? AND bs.expires_at>? AND s.active=1''',(token_digest(token),timestamp())).fetchone()
        if not session:raise HTTPException(401,'Buyer session has expired. Please sign in again.')
        return dict(session)
    finally:db.close()

def confirm_buyer(db,request:Request,staff_id:int,pin:Optional[str]):
    """Prefer the secure buyer session; accept a PIN for first-time sign-in."""
    # When a PIN is supplied, validate it even if this browser also has a
    # session. This prevents a malformed or stale form submission from being
    # silently accepted with a different credential than the one entered.
    if pin:
        return confirm_staff(db,staff_id,pin,request.client.host if request.client else 'unknown')
    try:
        buyer=require_buyer(request)
        if buyer['id']!=staff_id:raise HTTPException(403,'This browser is signed in as another staff member.')
        return db.execute('SELECT * FROM staff WHERE id=? AND active=1',(staff_id,)).fetchone()
    except HTTPException:
        raise

def valid_pin(pin): return isinstance(pin,str) and re.fullmatch(r'[0-9]{4}',pin) is not None

def confirm_staff(db,staff_id,pin,ip='unknown'):
    staff=db.execute('SELECT * FROM staff WHERE id=? AND active=1',(staff_id,)).fetchone()
    if not valid_pin(pin) or not staff:
        raise HTTPException(401,'Staff name or PIN is incorrect.')
    key=f'staff:{staff_id}'
    source=f'source:{ip}'
    try:
        pin_throttle.attempt(key,limit=5,window=600)
        pin_throttle.attempt(source,limit=150,window=600)
    except ValueError as e:raise HTTPException(429,str(e))
    if not verify_secret(pin,staff['pin_hash']):raise HTTPException(401,'Staff name or PIN is incorrect.')
    pin_throttle.reset(key)
    return staff

def public_url(path:str)->str:
    return f'{PUBLIC_ORIGIN}{path}' if PUBLIC_ORIGIN else path

def product_rows(db):
    products=[]
    for row in db.execute('SELECT p.*,c.name category FROM products p JOIN categories c ON c.id=p.category_id WHERE p.archived=0 ORDER BY c.sort_order,p.sort_order,p.name'):
        product=dict(row)
        # A server-generated filename is used below, never an administrator
        # supplied path. The static fallback keeps every card visually complete.
        product['image_url']=f"/product-images/{product['image_filename']}" if product.get('image_filename') else '/assets/image-not-available.svg'
        products.append(product)
    return products

def public_session(db):
    s=current_session(db)
    if not s:return {'id':None,'date':lagos_date(),'status':'closed','closes_at':None}
    status='open' if get_open_session(db) and get_open_session(db)['id']==s['id'] else 'closed'
    return {'id':s['id'],'date':s['session_date'],'status':status,'closes_at':s['closes_at']}

def settings(db):return {r['key']:r['value'] for r in db.execute('SELECT key,value FROM settings')}

def secure_setting(db,key):
    row=db.execute('SELECT value FROM secure_settings WHERE key=?',(key,)).fetchone()
    return decrypt_server_secret(row['value']) if row else ''

def set_secure_setting(db,key,value):
    value=value.strip()
    if value:
        db.execute('INSERT INTO secure_settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at',(key,encrypt_server_secret(value),timestamp()))
    else:
        db.execute('DELETE FROM secure_settings WHERE key=?',(key,))

def paystack_secret(db):
    return secure_setting(db,'paystack_secret_key') or PAYSTACK_SECRET_KEY

def configure_paystack(db):
    secret=paystack_secret(db)
    paystack.configure(secret)
    return bool(secret)

def configured_admin_ids(db,key):
    try:
        values=json.loads(settings(db).get(key,'[]'))
        return {int(value) for value in values if int(value)>0}
    except (TypeError,ValueError,json.JSONDecodeError):return set()

def require_financial_approver(db,user,setting_key,action):
    approved=configured_admin_ids(db,setting_key)
    if approved and user['id'] not in approved:
        raise HTTPException(403,f'You are not authorised to {action}.')

def admin_settings(db):
    result=settings(db)
    result['paystack_checkout_configured']=configure_paystack(db)
    result['paystack_secret_configured']=bool(paystack_secret(db))
    result['paystack_mode']=result.get('paystack_mode',PAYSTACK_MODE)
    result['admin_users']=[{'id':row['id'],'username':row['username']} for row in db.execute('SELECT id,username FROM admins ORDER BY username')]
    result['wallet_funding_approver_ids']=sorted(configured_admin_ids(db,'wallet_funding_approver_ids'))
    result['wallet_refund_approver_ids']=sorted(configured_admin_ids(db,'wallet_refund_approver_ids'))
    return result

def setting_enabled(values,key):
    return str(values.get(key,'0')).strip().lower() in ('1','true','yes','on')

def payment_features(db):
    values=settings(db)
    # A master wallet/credit switch governs new activity only. Existing ledger
    # balances remain available for accounting, refunds, and repayments.
    advanced=setting_enabled(values,'advanced_payments_enabled')
    wallet=advanced and setting_enabled(values,'wallet_enabled')
    credit=advanced and setting_enabled(values,'credit_enabled')
    checkout=setting_enabled(values,'paystack_checkout_enabled') and configure_paystack(db)
    return {
        'transfer_checkout_enabled':setting_enabled(values,'transfer_checkout_enabled'),
        'advanced_payments_enabled':advanced,
        'wallet_enabled':wallet,
        'wallet_funding_enabled':wallet and setting_enabled(values,'wallet_funding_enabled'),
        'wallet_checkout_enabled':wallet and setting_enabled(values,'wallet_checkout_enabled'),
        'credit_enabled':credit,
        'credit_checkout_enabled':credit and setting_enabled(values,'credit_checkout_enabled'),
        'payment_window_minutes':max(1,min(120,int(values.get('payment_window_minutes','30') or 30))),
        'paystack_checkout_enabled':checkout,
        'paystack_checkout_available':configure_paystack(db),
        'paystack_mode':values.get('paystack_mode',PAYSTACK_MODE),
    }

def paystack_dva_fee_kobo(amount_kobo):
    """Pass Paystack DVA's 1%, capped at ₦300, to the funding customer."""
    return min((amount_kobo+99)//100,30_000)

def paystack_customer_fee_kobo(wallet_credit_kobo):
    # Customer-facing fees are always whole ₦10 units. Recalculate against
    # the transfer total because Paystack charges on the amount received.
    transfer=wallet_credit_kobo
    while True:
        fee=((paystack_dva_fee_kobo(transfer)+999)//1000)*1000
        updated=wallet_credit_kobo+fee
        if updated==transfer:return fee
        transfer=updated

def paystack_api(db,path,payload,method='POST'):
    secret=secure_setting(db,'paystack_secret_key')
    if not secret:raise HTTPException(409,'Save the Paystack secret key in Admin Settings first.')
    data=json.dumps(payload).encode('utf-8')
    request=UrlRequest('https://api.paystack.co'+path,data=data,headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json','Accept':'application/json'},method=method)
    try:
        with urlopen(request,timeout=15) as response:result=json.loads(response.read().decode('utf-8'))
    except HTTPError as exc:
        try:message=json.loads(exc.read().decode('utf-8')).get('message','Paystack rejected the request.')
        except Exception:message='Paystack rejected the request.'
        raise HTTPException(502,message)
    except (URLError,TimeoutError,OSError):raise HTTPException(503,'Could not reach Paystack. Try again shortly.')
    if not result.get('status'):raise HTTPException(502,result.get('message','Paystack could not complete the request.'))
    return result.get('data') or {}

def wallet_balance_kobo(db,staff_id):
    return db.execute('SELECT COALESCE(SUM(amount_kobo),0) FROM wallet_ledger WHERE staff_id=?',(staff_id,)).fetchone()[0]

def credit_account(db,staff_id):
    facility=db.execute('SELECT * FROM credit_facilities WHERE staff_id=?',(staff_id,)).fetchone()
    debt=db.execute('SELECT COALESCE(SUM(amount_kobo),0) FROM credit_ledger WHERE staff_id=?',(staff_id,)).fetchone()[0]
    limit=facility['limit_kobo'] if facility else 0
    return {'limit_kobo':limit,'debt_kobo':debt,'available_kobo':max(0,limit-debt),
        'active':bool(facility and facility['active']),'repayment_days':facility['repayment_days'] if facility else 7}

def order_funding(db,order_id):
    manual=db.execute('SELECT COALESCE(SUM(amount_kobo),0) FROM payment_allocations WHERE order_id=?',(order_id,)).fetchone()[0]
    wallet=-db.execute("SELECT COALESCE(SUM(amount_kobo),0) FROM wallet_ledger WHERE order_id=? AND entry_type='order_payment'",(order_id,)).fetchone()[0]
    credit=db.execute("SELECT COALESCE(SUM(amount_kobo),0) FROM credit_ledger WHERE order_id=? AND entry_type='purchase'",(order_id,)).fetchone()[0]
    paystack_paid=db.execute("SELECT COALESCE(SUM(amount_kobo),0) FROM payment_attempts WHERE order_id=? AND status='paid'",(order_id,)).fetchone()[0]
    return {'manual_kobo':manual,'wallet_kobo':wallet,'credit_kobo':credit,'paystack_kobo':paystack_paid,'paid_kobo':manual+wallet+credit+paystack_paid}

def active_paystack_attempt(db,order_id):
    """Return an unfinished provider attempt that still reserves this order."""
    return db.execute("SELECT * FROM payment_attempts WHERE order_id=? AND provider='paystack' AND status IN ('initialized','pending') ORDER BY id DESC LIMIT 1",(order_id,)).fetchone()

def order_paid_kobo(db,order_id):
    return order_funding(db,order_id)['paid_kobo']

def staff_account(db,staff_id):
    staff=db.execute('SELECT id,full_name,active FROM staff WHERE id=?',(staff_id,)).fetchone()
    if not staff: raise HTTPException(404,'Staff member not found.')
    rows=db.execute('''SELECT o.*,COALESCE(SUM(pa.amount_kobo),0) paid_kobo
        FROM orders o LEFT JOIN payment_allocations pa ON pa.order_id=o.id
        WHERE o.staff_id=? AND o.fulfilment_status!='cancelled'
        GROUP BY o.id ORDER BY o.created_at,o.id''',(staff_id,)).fetchall()
    rows=[dict(row) for row in rows]
    for row in rows:
        funding=order_funding(db,row['id'])
        row['paid_kobo']=funding['paid_kobo']
    purchases=sum(row['total_kobo'] for row in rows)
    paid=sum(row['paid_kobo'] for row in rows)
    outstanding=purchases-paid
    return {'staff_id':staff['id'],'staff_name':staff['full_name'],'active':bool(staff['active']),
        'total_orders':len(rows),'total_purchases_kobo':purchases,'verified_payments_kobo':paid,
        'outstanding_kobo':outstanding,'last_order_at':rows[-1]['created_at'] if rows else None,
        'wallet_balance_kobo':wallet_balance_kobo(db,staff_id),'credit':credit_account(db,staff_id),
        'orders':[{'id':row['id'],'reference':row['reference'],'total_kobo':row['total_kobo'],'paid_kobo':row['paid_kobo'],'outstanding_kobo':row['total_kobo']-row['paid_kobo'],'payment_status':row['payment_status'],'created_at':row['created_at']} for row in rows]}

def refresh_order_payment_state(db,order_id,admin_id=None):
    order=db.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
    paid=order_paid_kobo(db,order_id)
    if paid>order['total_kobo']: raise HTTPException(409,'Recorded payments exceed this order total.')
    if paid==order['total_kobo']:
        db.execute('UPDATE orders SET payment_status=?,verified_at=?,verified_by=?,payment_reverification_required=0,updated_at=? WHERE id=?',('verified',timestamp(),admin_id,timestamp(),order_id))
    elif paid:
        db.execute('UPDATE orders SET payment_status=?,verified_at=NULL,verified_by=NULL,updated_at=? WHERE id=?',('claimed',timestamp(),order_id))
    return paid

def record_payment(db,staff_id,amount_kobo,admin_id,notes='',target_order_id=None,request_key=None):
    if request_key:
        existing=db.execute('SELECT id,staff_id FROM payment_ledger WHERE request_key=?',(request_key,)).fetchone()
        if existing:
            if existing['staff_id']!=staff_id: raise HTTPException(409,'This payment request belongs to another staff member.')
            return existing['id'],[],staff_account(db,staff_id)
    account=staff_account(db,staff_id)
    if amount_kobo<=0 or amount_kobo>account['outstanding_kobo']:
        raise HTTPException(422,'Payment must be greater than zero and no more than the outstanding balance.')
    outstanding=[order for order in account['orders'] if order['outstanding_kobo']>0]
    awaiting_paystack={row['order_id'] for row in db.execute("SELECT order_id FROM payment_attempts WHERE staff_id=? AND provider='paystack' AND status IN ('initialized','pending')",(staff_id,))}
    if target_order_id is not None:
        outstanding=[order for order in outstanding if order['id']==target_order_id]
        if not outstanding: raise HTTPException(422,'The selected order has no outstanding balance for this staff member.')
        if outstanding[0]['id'] in awaiting_paystack:
            raise HTTPException(409,'This order has a Paystack payment awaiting verification. Recheck it before recording another payment.')
        if amount_kobo>outstanding[0]['outstanding_kobo']:
            raise HTTPException(422,'A payment targeted to one order cannot exceed that order balance.')
    else:
        outstanding=[order for order in outstanding if order['id'] not in awaiting_paystack]
        if amount_kobo>sum(order['outstanding_kobo'] for order in outstanding):
            raise HTTPException(409,'A Paystack payment is awaiting verification for one or more orders. Recheck or reconcile it before recording another payment.')
    remaining=amount_kobo;allocations=[]
    for order in outstanding:
        allocated=min(remaining,order['outstanding_kobo'])
        if allocated:
            allocations.append((order['id'],allocated));remaining-=allocated
        if not remaining: break
    if remaining: raise HTTPException(409,'Could not allocate the confirmed payment safely.')
    now=timestamp()
    cur=db.execute('INSERT INTO payment_ledger(staff_id,amount_kobo,verified_by,verified_at,notes,created_at,request_key) VALUES(?,?,?,?,?,?,?)',(staff_id,amount_kobo,admin_id,now,notes.strip(),now,request_key))
    db.executemany('INSERT INTO payment_allocations(payment_id,order_id,amount_kobo) VALUES(?,?,?)',[(cur.lastrowid,order_id,amount) for order_id,amount in allocations])
    for order_id,_ in allocations: refresh_order_payment_state(db,order_id,admin_id)
    audit(db,f'admin:{admin_id}','debt-payment-recorded','staff',staff_id,json.dumps({'payment_id':cur.lastrowid,'amount_kobo':amount_kobo,'allocations':allocations},separators=(',',':')))
    return cur.lastrowid,allocations,staff_account(db,staff_id)

@app.get('/api/health')
def health():return {'ok':True,'application':'PFG Cravings','version':'1.0.0'}

@app.get('/api/public/bootstrap')
def bootstrap(db=Depends(get_db)):
    payment=settings(db)
    payment['features']=payment_features(db)
    return {'products':product_rows(db),'categories':[dict(r) for r in db.execute('SELECT * FROM categories ORDER BY sort_order,name')],'staff':[{'id':r['id'],'full_name':r['full_name']} for r in db.execute('SELECT id,full_name FROM staff WHERE active=1 ORDER BY full_name')], 'session':public_session(db),'payment':payment,'urls':{'buyer':public_url('/'),'admin':public_url('/admin')}}

class Item(BaseModel):
    product_id:int=Field(ge=1)
    quantity:int=Field(ge=1,le=99)
class OrderRequest(BaseModel):
    staff_id:int=Field(ge=1)
    pin:Optional[str]=None
    items:list[Item]=Field(min_length=1,max_length=60)
    notes:str=Field(default='',max_length=400)
    paid_claimed:bool=False
    payment_method:str=Field(default='transfer',max_length=30)
    request_key:str=Field(min_length=8,max_length=90)
class Identity(BaseModel):
    staff_id:int
    pin:Optional[str]=None

@app.post('/api/public/verify-identity')
def verify_identity(p:Identity,request:Request,response:Response,db=Depends(get_db)):
    """Verify a buyer before the browser is allowed to show the catalogue."""
    staff=confirm_staff(db,p.staff_id,p.pin,request.client.host if request.client else 'unknown')
    session_token=secure_token()
    # The server record limits a stolen token, while the browser cookie is a
    # session cookie: it is discarded when the customer closes the browser.
    expire=(datetime.now(timezone.utc)+timedelta(hours=10)).isoformat(timespec='seconds')
    db.execute('DELETE FROM buyer_sessions WHERE expires_at<?',(timestamp(),))
    db.execute('INSERT INTO buyer_sessions(token_hash,staff_id,expires_at) VALUES(?,?,?)',(token_digest(session_token),staff['id'],expire))
    response.set_cookie('pfg_buyer',session_token,httponly=True,secure=SECURE_COOKIES,samesite='lax',path='/')
    return {'staff_id':staff['id'],'staff_name':staff['full_name']}

@app.get('/api/public/me')
def buyer_me(buyer=Depends(require_buyer)):
    return {'staff_id':buyer['id'],'staff_name':buyer['full_name']}

@app.post('/api/public/logout')
def buyer_logout(request:Request,response:Response,buyer=Depends(require_buyer),db=Depends(get_db)):
    db.execute('DELETE FROM buyer_sessions WHERE token_hash=?',(token_digest(request.cookies.get('pfg_buyer','')),))
    response.delete_cookie('pfg_buyer',path='/')
    return {'ok':True}

class OrderUpdate(OrderRequest):
    reference:str
class CancelRequest(Identity):
    reference:str


def validated_items(db,items):
    seen=set(); out=[];total=0
    for item in items:
        if item.product_id in seen:raise HTTPException(422,'Remove duplicate product entries.')
        seen.add(item.product_id)
        row=db.execute('SELECT * FROM products WHERE id=? AND archived=0 AND available=1',(item.product_id,)).fetchone()
        if not row:raise HTTPException(409,'One or more products are no longer available.')
        if row['price_kobo'] is None:raise HTTPException(409,'A selected product does not have a price yet.')
        line=row['price_kobo']*item.quantity
        total+=line
        if total>1_000_000_000_00:raise HTTPException(422,'Order amount exceeds the allowed limit.')
        out.append((row['id'],row['name'],row['price_kobo'],item.quantity,line))
    return out,total

def order_details(db,row):
    record=dict(row)
    record['items']=[dict(r) for r in db.execute('SELECT product_id,name_snapshot,unit_kobo,quantity,line_kobo FROM order_items WHERE order_id=? ORDER BY id',(row['id'],))]
    record['staff_name']=db.execute('SELECT full_name FROM staff WHERE id=?',(row['staff_id'],)).fetchone()['full_name']
    funding=order_funding(db,row['id'])
    record['paid_kobo']=funding['paid_kobo']
    record['wallet_paid_kobo']=funding['wallet_kobo']
    record['credit_paid_kobo']=funding['credit_kobo']
    record['wallet_refunded_kobo']=db.execute("SELECT COALESCE(SUM(amount_kobo),0) FROM wallet_ledger WHERE order_id=? AND entry_type='refund'",(row['id'],)).fetchone()[0]
    # A wallet refund cannot exceed money already confirmed for the order.
    # Unpaid orders should be amended instead of being given store credit.
    record['wallet_refundable_kobo']=max(0,min(row['total_kobo'],funding['paid_kobo'])-record['wallet_refunded_kobo'])
    attempt=db.execute('SELECT reference,status,payment_channel,error_message,initialized_at,verified_at,last_checked_at FROM payment_attempts WHERE order_id=?',(row['id'],)).fetchone()
    record['payment_attempt']=dict(attempt) if attempt else None
    record['outstanding_kobo']=0 if row['fulfilment_status']=='cancelled' else row['total_kobo']-record['paid_kobo']
    # A payment claim is not a receipt.  A buyer receives a receipt only when
    # the full amount has a confirmed ledger allocation.
    record['document_type']='receipt' if (
        row['fulfilment_status']!='cancelled'
        and row['payment_status']=='verified'
        and record['paid_kobo']>=row['total_kobo']
    ) else 'invoice'
    record['receipt_url']=public_url('/order/'+quote(record['reference'],safe=''))
    return record

def plan_order_payment(db,staff_id,total,method):
    """Validate a selectable payment source and return its ledger split.

    Transfer is intentionally the legacy default. Wallet and credit are only
    usable when their feature flags are explicitly enabled by an administrator.
    """
    features=payment_features(db)
    method=(method or 'transfer').strip().lower()
    if method not in ('transfer','paystack','wallet','wallet_transfer','credit','wallet_credit'):
        raise HTTPException(422,'Choose a valid payment method.')
    if method=='transfer':
        if not features['transfer_checkout_enabled']:raise HTTPException(409,'This payment option is not available.')
        # A customer should never have to remember to spend their own wallet
        # balance first.  The server enforces this too, so an outdated browser
        # cannot accidentally leave available wallet funds unused.
        wallet=min(wallet_balance_kobo(db,staff_id),total) if features['wallet_checkout_enabled'] else 0
        if wallet:
            return 'wallet_transfer',wallet,0,total-wallet
        return method,0,0,total
    if method=='paystack':
        if not features['paystack_checkout_enabled']:
            raise HTTPException(409,'This payment option is not available.')
        return method,0,0,total
    if method.startswith('wallet'):
        if not features['wallet_checkout_enabled']:raise HTTPException(409,'This payment option is not available.')
        wallet=min(wallet_balance_kobo(db,staff_id),total)
        if method=='wallet' and wallet<total:raise HTTPException(409,'Your wallet balance is not enough for this order.')
    else: wallet=0
    remaining=total-wallet
    if method=='wallet_transfer':
        if wallet<=0:raise HTTPException(409,'Your wallet has no balance to apply. Use bank transfer.')
        if remaining and not features['transfer_checkout_enabled']:raise HTTPException(409,'This payment option is not available.')
        return method,wallet,0,remaining
    if method in ('credit','wallet_credit'):
        if not features['credit_checkout_enabled']:raise HTTPException(409,'This payment option is not available.')
        credit=credit_account(db,staff_id)
        if not credit['active'] or credit['available_kobo']<remaining:
            raise HTTPException(409,'Your approved credit is not enough for this order.')
        return method,wallet,remaining,0
    return method,wallet,0,remaining

def order_snapshot(db,row):
    """Return the immutable before-image used for controlled admin amendments."""
    record=dict(row)
    record['items']=[dict(r) for r in db.execute('SELECT product_id,name_snapshot,unit_kobo,quantity,line_kobo FROM order_items WHERE order_id=? ORDER BY id',(row['id'],))]
    return record

@app.post('/api/public/orders',status_code=201)
def submit_order(p:OrderRequest,request:Request,db=Depends(get_db)):
    confirm_buyer(db,request,p.staff_id,p.pin)
    db.execute('BEGIN IMMEDIATE')
    try:
        past=db.execute('SELECT * FROM orders WHERE request_key=? AND staff_id=?',(p.request_key,p.staff_id)).fetchone()
        if past:
            db.commit();return order_details(db,past)
        previous_outstanding=staff_account(db,p.staff_id)['outstanding_kobo']
        s=get_open_session(db)
        if not s:raise HTTPException(409,'Ordering is currently closed.')
        existing=db.execute("SELECT reference FROM orders WHERE session_id=? AND staff_id=? AND fulfilment_status!='cancelled'",(s['id'],p.staff_id)).fetchone()
        if existing:raise HTTPException(409,f'You already have an order for this session ({existing["reference"]}). Use My Orders to update it.')
        lines,total=validated_items(db,p.items)
        method,wallet_paid,credit_paid,transfer_due=plan_order_payment(db,p.staff_id,total,p.payment_method)
        now=timestamp()
        ref='PFG-'+datetime.now(timezone.utc).strftime('%y%m%d')+'-'+secrets.token_hex(3).upper()
        pay='verified' if not transfer_due else ('claimed' if method!='paystack' and (p.paid_claimed or wallet_paid) else 'unpaid')
        cur=db.execute('INSERT INTO orders(reference,session_id,staff_id,request_key,total_kobo,payment_status,fulfilment_status,notes,created_at,updated_at,payment_method,wallet_paid_kobo,credit_paid_kobo,transfer_due_kobo) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ref,s['id'],p.staff_id,p.request_key,total,pay,'submitted',p.notes.strip(),now,now,method,wallet_paid,credit_paid,transfer_due))
        oid=cur.lastrowid
        db.executemany('INSERT INTO order_items(order_id,product_id,name_snapshot,unit_kobo,quantity,line_kobo) VALUES(?,?,?,?,?,?)',[(oid,*line) for line in lines])
        if wallet_paid:
            db.execute('INSERT INTO wallet_ledger(staff_id,order_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)',(
                p.staff_id,oid,-wallet_paid,'order_payment',f'{p.request_key}:wallet',f'Wallet payment for {ref}',f'staff:{p.staff_id}',now))
        if credit_paid:
            db.execute('INSERT INTO credit_ledger(staff_id,order_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)',(
                p.staff_id,oid,credit_paid,'purchase',f'{p.request_key}:credit',f'Credit purchase for {ref}',f'staff:{p.staff_id}',now))
        audit(db,'staff:'+str(p.staff_id),'order-created','order',oid)
        db.commit()
        result=order_details(db,db.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone())
        result['debt_summary']={'previous_outstanding_kobo':previous_outstanding,'current_order_kobo':total,'outstanding_after_kobo':staff_account(db,p.staff_id)['outstanding_kobo']}
        return result
    except Exception:
        db.rollback();raise

class PaystackCheckoutRequest(Identity):
    email:str=Field(min_length=5,max_length=254)

def payment_attempt_payload(row):
    return {key:row[key] for key in ('reference','status','amount_kobo','currency','payment_channel','error_message','initialized_at','verified_at','last_checked_at','check_count')}

def paystack_order_for_staff(db,reference,staff_id):
    order=db.execute('SELECT * FROM orders WHERE reference=? AND staff_id=?',(reference,staff_id)).fetchone()
    if not order:raise HTTPException(404,'Order not found.')
    if order['fulfilment_status']=='cancelled':raise HTTPException(409,'A cancelled order cannot be paid.')
    if order['payment_method']!='paystack':raise HTTPException(409,'This order was not created for Paystack Checkout.')
    return order

def next_paystack_reference(order_id):
    return f'PFGPS-{order_id}-{secrets.token_hex(8).upper()}'

def initialize_paystack_attempt(db,order,email):
    configure_paystack(db)
    email=email.strip().lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):raise HTTPException(422,'Enter a valid email address for Paystack Checkout.')
    existing=db.execute('SELECT * FROM payment_attempts WHERE order_id=? AND provider=?',(order['id'],'paystack')).fetchone()
    if existing and existing['status']=='paid':return payment_attempt_payload(existing)
    now=timestamp()
    if existing:
        reference=existing['reference'] if existing['authorization_url'] and existing['status'] in ('initialized','pending') else next_paystack_reference(order['id'])
        db.execute("UPDATE payment_attempts SET reference=?,email=?,amount_kobo=?,currency='NGN',status='initialized',authorization_url='',access_code='',provider_status='',provider_reference='',payment_channel='',error_message='',initialized_at=?,verified_at=NULL,last_checked_at=NULL,check_count=0,updated_at=? WHERE id=?",(
            reference,email,order['total_kobo'],now,now,existing['id']))
    else:
        reference=next_paystack_reference(order['id'])
        db.execute("INSERT INTO payment_attempts(order_id,staff_id,provider,reference,email,amount_kobo,currency,status,initialized_at,updated_at) VALUES(?,?,?,?,?,?,?,'initialized',?,?)",(
            order['id'],order['staff_id'],'paystack',reference,email,order['total_kobo'],'NGN',now,now))
    try:
        checkout=paystack.initialize(email,order['total_kobo'],reference,{'order_reference':order['reference'],'order_id':order['id']})
    except paystack.PaystackError as exc:
        db.execute("UPDATE payment_attempts SET status='verification_error',error_message=?,updated_at=? WHERE order_id=? AND provider='paystack'",(str(exc)[:400],timestamp(),order['id']))
        audit(db,'paystack','checkout-initialization-failed','order',order['id'],str(exc)[:400])
        raise HTTPException(503 if exc.unavailable else 502,str(exc))
    db.execute("UPDATE payment_attempts SET authorization_url=?,access_code=?,status='pending',updated_at=? WHERE order_id=? AND provider='paystack'",(checkout['authorization_url'],checkout['access_code'],timestamp(),order['id']))
    audit(db,'staff:'+str(order['staff_id']),'checkout-initialized','order',order['id'],reference)
    return {**payment_attempt_payload(db.execute('SELECT * FROM payment_attempts WHERE order_id=?',(order['id'],)).fetchone()),'authorization_url':checkout['authorization_url']}

def verify_paystack_attempt(db,attempt,force=False):
    configure_paystack(db)
    if attempt['status']=='paid':return payment_attempt_payload(attempt)
    if attempt['check_count']>=PAYSTACK_MAX_VERIFY_CHECKS and not force:
        raise HTTPException(429,'The verification limit has been reached. The seller can recheck this payment from the dashboard.')
    if not force and attempt['last_checked_at']:
        try:
            last=datetime.fromisoformat(attempt['last_checked_at'])
            if datetime.now(timezone.utc)-last<timedelta(seconds=PAYSTACK_VERIFY_INTERVAL_SECONDS):
                raise HTTPException(429,'Please wait briefly before checking this payment again.')
        except ValueError:pass
    now=timestamp()
    try:data=paystack.verify(attempt['reference'])
    except paystack.PaystackError as exc:
        db.execute("UPDATE payment_attempts SET status='verification_error',error_message=?,last_checked_at=?,check_count=check_count+1,updated_at=? WHERE id=?",(str(exc)[:400],now,now,attempt['id']))
        audit(db,'paystack','checkout-verification-error','order',attempt['order_id'],str(exc)[:400])
        raise HTTPException(503 if exc.unavailable else 502,str(exc))
    provider_status=str(data.get('status') or '').lower()
    provider_reference=str(data.get('reference') or '')
    amount=data.get('amount')
    currency=str(data.get('currency') or '').upper()
    channel=str(data.get('channel') or '')
    terminal={'failed':'failed','abandoned':'cancelled','reversed':'cancelled','expired':'expired'}
    if provider_status=='success':
        if provider_reference!=attempt['reference'] or not isinstance(amount,int) or amount!=attempt['amount_kobo'] or currency!='NGN':
            message='Paystack verification did not match this order amount, reference, or currency.'
            db.execute("UPDATE payment_attempts SET status='verification_error',provider_status=?,provider_reference=?,payment_channel=?,error_message=?,last_checked_at=?,check_count=check_count+1,updated_at=? WHERE id=?",(provider_status,provider_reference,channel,message,now,now,attempt['id']))
            audit(db,'paystack','checkout-verification-mismatch','order',attempt['order_id'],message)
            raise HTTPException(409,message)
        db.execute('BEGIN IMMEDIATE')
        try:
            current=db.execute('SELECT * FROM payment_attempts WHERE id=?',(attempt['id'],)).fetchone()
            if current['status']!='paid':
                db.execute("UPDATE payment_attempts SET status='paid',provider_status=?,provider_reference=?,payment_channel=?,error_message='',verified_at=?,last_checked_at=?,check_count=check_count+1,updated_at=? WHERE id=?",(provider_status,provider_reference,channel,now,now,now,attempt['id']))
                db.execute("UPDATE orders SET payment_source='paystack',payment_reference=?,payment_verified_at=?,payment_error='',updated_at=? WHERE id=?",(attempt['reference'],now,now,attempt['order_id']))
                refresh_order_payment_state(db,attempt['order_id'])
                audit(db,'paystack','checkout-payment-verified','order',attempt['order_id'],attempt['reference'])
            db.commit()
        except Exception:db.rollback();raise
    else:
        status=terminal.get(provider_status,'pending')
        message='' if status=='pending' else f'Paystack reported this payment as {status}.'
        db.execute('UPDATE payment_attempts SET status=?,provider_status=?,provider_reference=?,payment_channel=?,error_message=?,last_checked_at=?,check_count=check_count+1,updated_at=? WHERE id=?',(status,provider_status,provider_reference,channel,message,now,now,attempt['id']))
    return payment_attempt_payload(db.execute('SELECT * FROM payment_attempts WHERE id=?',(attempt['id'],)).fetchone())

@app.post('/api/public/orders/{reference}/paystack/initialize')
def start_paystack_checkout(reference:str,p:PaystackCheckoutRequest,request:Request,db=Depends(get_db)):
    confirm_buyer(db,request,p.staff_id,p.pin)
    if not payment_features(db)['paystack_checkout_enabled']:
        raise HTTPException(409,'This payment option is not available.')
    return initialize_paystack_attempt(db,paystack_order_for_staff(db,reference,p.staff_id),p.email)

@app.post('/api/public/orders/{reference}/paystack/verify')
def check_paystack_checkout(reference:str,p:Identity,request:Request,db=Depends(get_db)):
    confirm_buyer(db,request,p.staff_id,p.pin)
    order=paystack_order_for_staff(db,reference,p.staff_id)
    attempt=db.execute('SELECT * FROM payment_attempts WHERE order_id=? AND provider=?',(order['id'],'paystack')).fetchone()
    if not attempt:raise HTTPException(409,'Start Paystack Checkout before checking payment.')
    return verify_paystack_attempt(db,attempt)

@app.post('/api/admin/payment-attempts/{reference}/recheck')
def admin_recheck_paystack(reference:str,user=Depends(require_admin),db=Depends(get_db)):
    attempt=db.execute("SELECT * FROM payment_attempts WHERE reference=? AND provider='paystack'",(reference,)).fetchone()
    if not attempt:raise HTTPException(404,'Payment attempt not found.')
    result=verify_paystack_attempt(db,attempt,force=True)
    audit(db,'admin:'+str(user['id']),'checkout-payment-rechecked','order',attempt['order_id'],reference)
    return result

@app.post('/api/public/my-orders')
def my_orders(p:Identity,request:Request,db=Depends(get_db)):
    confirm_buyer(db,request,p.staff_id,p.pin)
    rows=db.execute('SELECT * FROM orders WHERE staff_id=? ORDER BY id DESC LIMIT 100',(p.staff_id,)).fetchall()
    return [order_details(db,r) for r in rows]

@app.post('/api/public/receipt')
def receipt(p:CancelRequest,request:Request,db=Depends(get_db)):
    confirm_buyer(db,request,p.staff_id,p.pin)
    row=db.execute('SELECT * FROM orders WHERE reference=? AND staff_id=?',(p.reference,p.staff_id)).fetchone()
    if not row:raise HTTPException(404,'Order not found.')
    result=order_details(db,row)
    account=staff_account(db,p.staff_id)
    result['debt_summary']={'previous_outstanding_kobo':max(0,account['outstanding_kobo']-result['outstanding_kobo']),'current_order_kobo':result['total_kobo'],'outstanding_after_kobo':account['outstanding_kobo']}
    return result

@app.post('/api/public/account-summary')
def account_summary(p:Identity,request:Request,db=Depends(get_db)):
    staff=confirm_buyer(db,request,p.staff_id,p.pin)
    result=staff_account(db,staff['id'])
    result['features']=payment_features(db)
    return result

class WalletFundingRequest(BaseModel):
    staff_id:int=Field(ge=1)
    pin:str
    amount_naira:str=Field(min_length=1,max_length=20)
    request_key:str=Field(min_length=8,max_length=90)

@app.post('/api/public/wallet/funding')
def request_wallet_funding(p:WalletFundingRequest,request:Request,db=Depends(get_db)):
    staff=confirm_buyer(db,request,p.staff_id,p.pin)
    features=payment_features(db)
    if not features['wallet_funding_enabled']:
        raise HTTPException(409,'This payment option is not available.')
    payment=settings(db)
    if not payment.get('bank_name') or not payment.get('account_number'):
        raise HTTPException(409,'This payment option is not available.')
    wallet_credit=parse_price(p.amount_naira)
    if wallet_credit is None or wallet_credit<=0:raise HTTPException(422,'Enter a positive funding amount.')
    if wallet_credit%100:raise HTTPException(422,'Wallet funding must be a whole naira amount.')
    transfer_fee=0
    amount=wallet_credit
    existing=db.execute('SELECT * FROM wallet_funding_requests WHERE request_key=?',(p.request_key,)).fetchone()
    if existing:
        if existing['staff_id']!=staff['id']:raise HTTPException(409,'This funding request belongs to another staff member.')
        return dict(existing)
    now=datetime.now(timezone.utc)
    expires=(now+timedelta(minutes=features['payment_window_minutes'])).isoformat(timespec='seconds')
    reference='WLT-'+now.strftime('%y%m%d')+'-'+secrets.token_hex(3).upper()
    db.execute('INSERT INTO wallet_funding_requests(reference,staff_id,amount_kobo,wallet_credit_kobo,fee_kobo,status,request_key,expires_at,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(
        reference,staff['id'],amount,wallet_credit,transfer_fee,'awaiting_transfer',p.request_key,expires,now.isoformat(timespec='seconds')))
    audit(db,f'staff:{staff["id"]}','wallet-funding-requested','wallet_funding',reference,json.dumps({'transfer_kobo':amount,'wallet_credit_kobo':wallet_credit,'fee_kobo':transfer_fee},separators=(',',':')))
    return {'reference':reference,'amount_kobo':amount,'wallet_credit_kobo':wallet_credit,'fee_kobo':transfer_fee,'status':'awaiting_transfer','expires_at':expires,
        'bank_name':payment['bank_name'],'account_name':payment.get('account_name',''),'account_number':payment['account_number'],
        'instructions':payment.get('payment_instructions',''),'automatic_confirmation':False}

@app.post('/api/public/orders/update')
def update_order(p:OrderUpdate,request:Request,db=Depends(get_db)):
    confirm_buyer(db,request,p.staff_id,p.pin)
    db.execute('BEGIN IMMEDIATE')
    try:
        order=db.execute('SELECT * FROM orders WHERE reference=? AND staff_id=?',(p.reference,p.staff_id)).fetchone()
        if not order:raise HTTPException(404,'Order not found.')
        s=get_open_session(db)
        if not s or s['id']!=order['session_id']:raise HTTPException(409,'This ordering session is closed.')
        if active_paystack_attempt(db,order['id']):
            raise HTTPException(409,'This order has a Paystack payment awaiting verification and cannot be changed yet.')
        if order['fulfilment_status'] in ('ready','collected','cancelled') or order['payment_status']=='verified' or order['payment_reverification_required'] or order_paid_kobo(db,order['id']):
            raise HTTPException(409,'This order requires administrator assistance to change.')
        lines,total=validated_items(db,p.items)
        db.execute('DELETE FROM order_items WHERE order_id=?',(order['id'],))
        db.executemany('INSERT INTO order_items(order_id,product_id,name_snapshot,unit_kobo,quantity,line_kobo) VALUES(?,?,?,?,?,?)',[(order['id'],*line) for line in lines])
        db.execute('UPDATE orders SET total_kobo=?,payment_status=?,notes=?,updated_at=? WHERE id=?',(total,'claimed' if p.paid_claimed else 'unpaid',p.notes.strip(),timestamp(),order['id']))
        audit(db,'staff:'+str(p.staff_id),'order-updated','order',order['id'])
        db.commit()
        return order_details(db,db.execute('SELECT * FROM orders WHERE id=?',(order['id'],)).fetchone())
    except Exception:
        db.rollback();raise

@app.post('/api/public/orders/cancel')
def cancel_order(p:CancelRequest,request:Request,db=Depends(get_db)):
    confirm_buyer(db,request,p.staff_id,p.pin)
    db.execute('BEGIN IMMEDIATE')
    try:
        order=db.execute('SELECT * FROM orders WHERE reference=? AND staff_id=?',(p.reference,p.staff_id)).fetchone()
        s=get_open_session(db)
        if not order:raise HTTPException(404,'Order not found.')
        if active_paystack_attempt(db,order['id']):
            raise HTTPException(409,'This order has a Paystack payment awaiting verification and cannot be cancelled yet.')
        if not s or s['id']!=order['session_id'] or order['payment_status']=='verified' or order['payment_reverification_required'] or order_paid_kobo(db,order['id']) or order['fulfilment_status']!='submitted':
            raise HTTPException(409,'Contact the administrator to cancel this order.')
        db.execute("UPDATE orders SET fulfilment_status='cancelled',updated_at=? WHERE id=?",(timestamp(),order['id']))
        audit(db,'staff:'+str(p.staff_id),'order-cancelled','order',order['id'])
        db.commit();return {'ok':True}
    except Exception:db.rollback();raise

class Login(BaseModel):
    username:str
    password:str

@app.post('/api/admin/login')
def admin_login(p:Login,request:Request,response:Response,db=Depends(get_db)):
    source=request.client.host if request.client else 'unknown'
    try:admin_throttle.attempt(f'admin:{source}',limit=12,window=600)
    except ValueError as e:raise HTTPException(429,str(e))
    user=db.execute('SELECT * FROM admins WHERE username=?',(p.username.strip(),)).fetchone()
    if not user or not verify_secret(p.password,user['password_hash']):raise HTTPException(401,'Invalid username or password.')
    admin_throttle.reset(f'admin:{source}')
    session_token=secure_token();csrf=secure_token();expire=(datetime.now(timezone.utc)+timedelta(hours=10)).isoformat(timespec='seconds')
    db.execute('DELETE FROM admin_sessions WHERE expires_at<?',(timestamp(),))
    db.execute('INSERT INTO admin_sessions(token_hash,admin_id,csrf,expires_at) VALUES(?,?,?,?)',(token_digest(session_token),user['id'],csrf,expire))
    # Do not persist administrator authentication across a new browser session.
    response.set_cookie('pfg_admin',session_token,httponly=True,secure=SECURE_COOKIES,samesite='lax',path='/')
    return {'username':user['username'],'csrf':csrf,'admin_url':public_url('/admin')}

@app.get('/api/admin/me')
def admin_me(user=Depends(require_admin)):
    return {'username':user['username'],'csrf':user['csrf']}

@app.post('/api/admin/logout')
def logout(request:Request,response:Response,user=Depends(require_admin),db=Depends(get_db)):
    db.execute('DELETE FROM admin_sessions WHERE token_hash=?',(token_digest(request.cookies.get('pfg_admin','')),))
    response.delete_cookie('pfg_admin',path='/')
    return {'ok':True}

@app.get('/api/admin/overview')
def overview(user=Depends(require_admin),db=Depends(get_db)):
    s=current_session(db);sid=s['id'] if s else -1
    rows=db.execute("SELECT * FROM orders WHERE session_id=? AND fulfilment_status!='cancelled' ORDER BY id DESC",(sid,)).fetchall()
    accounts=[staff_account(db,row['id']) for row in db.execute('SELECT id FROM staff')]
    return {'session':public_session(db),'recent':[order_details(db,r) for r in rows[:12]],'payment_features':payment_features(db),
        'stats':{'orders':len(rows),'items':sum(sum(x['quantity'] for x in db.execute('SELECT quantity FROM order_items WHERE order_id=?',(r['id'],))) for r in rows),'expected_kobo':sum(r['total_kobo'] for r in rows),'verified_kobo':sum(r['total_kobo'] for r in rows if r['payment_status']=='verified'),'claimed':sum(r['payment_status']=='claimed' for r in rows),'unpaid':sum(r['payment_status']=='unpaid' for r in rows),'collected':sum(r['fulfilment_status']=='collected' for r in rows),'total_debt_kobo':sum(account['outstanding_kobo'] for account in accounts),'staff_owing':sum(account['outstanding_kobo']>0 for account in accounts)}}

@app.get('/api/admin/orders')
def admin_orders(session_id:Optional[int]=None,start:Optional[str]=None,end:Optional[str]=None,status:Optional[str]=None,q:Optional[str]=None,page:int=1,user=Depends(require_admin),db=Depends(get_db)):
    where=['1=1'];args=[]
    if session_id is not None:where.append('o.session_id=?');args.append(session_id)
    if start:where.append('date(o.created_at,\'+01:00\')>=?');args.append(start)
    if end:where.append('date(o.created_at,\'+01:00\')<=?');args.append(end)
    if status:where.append('(o.payment_status=? OR o.fulfilment_status=?)');args.extend([status,status])
    if q:where.append('(o.reference LIKE ? OR s.full_name LIKE ?)');args.extend(['%'+q+'%']*2)
    sql=' FROM orders o JOIN staff s ON s.id=o.staff_id WHERE '+' AND '.join(where)
    total=db.execute('SELECT COUNT(*)'+sql,args).fetchone()[0]
    rows=db.execute('SELECT o.*'+sql+' ORDER BY o.id DESC LIMIT 25 OFFSET ?',args+[max(0,page-1)*25]).fetchall()
    return {'total':total,'page':max(1,page),'pages':max(1,(total+24)//25),'rows':[order_details(db,r) for r in rows]}

class PaymentChange(BaseModel):
    status:str
    notes:str=Field(default='',max_length=400)
@app.patch('/api/admin/orders/{order_id}/payment')
def admin_payment(order_id:int,p:PaymentChange,user=Depends(require_admin),db=Depends(get_db)):
    if p.status not in ('unpaid','claimed','verified'):raise HTTPException(422,'Invalid payment status.')
    row=db.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
    if not row:raise HTTPException(404,'Order not found.')
    if row['payment_method']=='paystack' and p.status=='verified' and row['payment_status']!='verified':
        raise HTTPException(409,'Recheck the Paystack transaction instead of manually confirming it.')
    if row['fulfilment_status']=='cancelled' and p.status=='verified':raise HTTPException(409,'Cannot verify a cancelled order.')
    paid=order_paid_kobo(db,order_id)
    if paid and p.status!='verified':raise HTTPException(409,'This order has confirmed payment records and cannot be returned to unpaid.')
    if p.status=='verified' and paid<row['total_kobo']:
        db.execute('BEGIN IMMEDIATE')
        try:
            record_payment(db,row['staff_id'],row['total_kobo']-paid,user['id'],p.notes,target_order_id=order_id)
            db.commit()
        except Exception: db.rollback();raise
        return {'ok':True,'message':'Full payment confirmed and allocated to this order.'}
    db.execute('UPDATE orders SET payment_status=?,verified_at=?,verified_by=?,payment_reverification_required=?,updated_at=? WHERE id=?',(p.status,timestamp() if p.status=='verified' else None,user['id'] if p.status=='verified' else None,0 if p.status=='verified' else row['payment_reverification_required'],timestamp(),order_id))
    audit(db,'admin:'+str(user['id']),'payment-'+p.status,'order',order_id,p.notes)
    return {'ok':True}

class FulfilmentChange(BaseModel):status:str
@app.patch('/api/admin/orders/{order_id}/fulfilment')
def admin_fulfilment(order_id:int,p:FulfilmentChange,user=Depends(require_admin),db=Depends(get_db)):
    if p.status not in ('submitted','preparing','ready','collected','cancelled'):raise HTTPException(422,'Invalid fulfilment status.')
    order=db.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
    if not order:raise HTTPException(404,'Order not found.')
    if p.status=='cancelled' and active_paystack_attempt(db,order_id):
        raise HTTPException(409,'This order has a Paystack payment awaiting verification and cannot be cancelled yet.')
    if p.status=='cancelled' and order_paid_kobo(db,order_id):raise HTTPException(409,'This order has confirmed payment. Record a refund or reconciliation before cancelling it.')
    if order['fulfilment_status']=='cancelled' and p.status!='cancelled':raise HTTPException(409,'Cancelled orders cannot be restored. Ask staff to submit a new order.')
    db.execute('UPDATE orders SET fulfilment_status=?,updated_at=? WHERE id=?',(p.status,timestamp(),order_id))
    audit(db,'admin:'+str(user['id']),'fulfilment-'+p.status,'order',order_id)
    return {'ok':True}

class AdminOrderEdit(BaseModel):
    items:list[Item]=Field(min_length=1,max_length=60)
    notes:str=Field(default='',max_length=400)
    reverify_payment:bool=False
    reason:str=Field(default='',max_length=300)

@app.put('/api/admin/orders/{order_id}')
def admin_edit_order(order_id:int,p:AdminOrderEdit,user=Depends(require_admin),db=Depends(get_db)):
    """Apply a controlled correction while preserving the former order state.

    If a verified total changes, an explicit acknowledgement is required and
    the payment is returned to ``claimed`` for a fresh seller verification.
    """
    db.execute('BEGIN IMMEDIATE')
    try:
        order=db.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
        if not order: raise HTTPException(404,'Order not found.')
        if order['fulfilment_status'] in ('cancelled','collected'):
            raise HTTPException(409,'Cancelled or collected orders cannot be amended.')
        if active_paystack_attempt(db,order_id):
            raise HTTPException(409,'This order has a Paystack payment awaiting verification and cannot be amended yet.')
        lines,total=validated_items(db,p.items)
        if total<order_paid_kobo(db,order_id):
            raise HTTPException(409,'The amended total cannot be less than payments already confirmed for this order.')
        total_changed=total!=order['total_kobo']
        if order['payment_status']=='verified' and total_changed and not p.reverify_payment:
            raise HTTPException(409,'This order has a verified payment. Confirm that payment must be re-verified before changing its total.')
        previous=order_snapshot(db,order)
        db.execute('INSERT INTO order_revisions(order_id,actor,reason,snapshot_json,created_at) VALUES(?,?,?,?,?)',(
            order_id,f'admin:{user["id"]}',p.reason.strip(),json.dumps(previous,separators=(',',':')),timestamp()))
        db.execute('DELETE FROM order_items WHERE order_id=?',(order_id,))
        db.executemany('INSERT INTO order_items(order_id,product_id,name_snapshot,unit_kobo,quantity,line_kobo) VALUES(?,?,?,?,?,?)',[(order_id,*line) for line in lines])
        payment='claimed' if order['payment_status']=='verified' and total_changed else order['payment_status']
        verified_at=None if payment!='verified' else order['verified_at']
        verified_by=None if payment!='verified' else order['verified_by']
        db.execute('UPDATE orders SET total_kobo=?,notes=?,payment_status=?,verified_at=?,verified_by=?,payment_reverification_required=?,updated_at=? WHERE id=?',(
            total,p.notes.strip(),payment,verified_at,verified_by,1 if payment=='claimed' and order['payment_status']=='verified' and total_changed else order['payment_reverification_required'],timestamp(),order_id))
        action='order-amended-reverification-required' if payment=='claimed' and order['payment_status']=='verified' and total_changed else 'order-amended'
        audit(db,f'admin:{user["id"]}',action,'order',order_id,p.reason)
        db.commit()
        return order_details(db,db.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone())
    except Exception:
        db.rollback()
        raise

@app.get('/api/admin/orders/{order_id}/revisions')
def admin_order_revisions(order_id:int,user=Depends(require_admin),db=Depends(get_db)):
    if not db.execute('SELECT 1 FROM orders WHERE id=?',(order_id,)).fetchone():
        raise HTTPException(404,'Order not found.')
    return [dict(row) for row in db.execute('SELECT id,actor,reason,snapshot_json,created_at FROM order_revisions WHERE order_id=? ORDER BY id DESC',(order_id,))]

@app.get('/api/admin/products')
def all_products(user=Depends(require_admin),db=Depends(get_db)):
    return {'products':product_rows(db),'categories':[dict(r) for r in db.execute('SELECT * FROM categories ORDER BY sort_order')]}

class ProductUpdate(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    category_id:int
    price_naira:Optional[str]=None
    available:bool=True
    sort_order:int=0

MAX_PRODUCT_IMAGE_BYTES=5*1024*1024
IMAGE_TYPES=(
    (b'\x89PNG\r\n\x1a\n','png'),
    (b'\xff\xd8\xff','jpg'),
    (b'RIFF', 'webp'),
)

def product_image_extension(data:bytes):
    """Accept only small, browser-safe raster formats based on file bytes."""
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'png'
    if data.startswith(b'\xff\xd8\xff'):
        return 'jpg'
    if len(data)>=12 and data.startswith(b'RIFF') and data[8:12]==b'WEBP':
        return 'webp'
    raise HTTPException(415,'Upload a PNG, JPEG, or WebP image.')

def remove_product_image(filename):
    if not filename or not re.fullmatch(r'[a-f0-9]{32}\.(?:png|jpg|webp)',filename):
        return
    try:(PRODUCT_IMAGE_DIR/filename).unlink(missing_ok=True)
    except OSError:logging.getLogger(__name__).warning('Could not remove old product image %s',filename)

def parse_price(text):
    if text is None or text=='':return None
    try:
        d=Decimal(str(text))
        if not d.is_finite() or d<0 or d>Decimal('1000000') or d.as_tuple().exponent < -2:raise ValueError()
        return int(d*100)
    except (InvalidOperation,ValueError,TypeError):raise HTTPException(422,'Provide a valid non-negative price with no more than two decimal places.')

@app.post('/api/admin/products')
def create_product(p:ProductUpdate,user=Depends(require_admin),db=Depends(get_db)):
    if not db.execute('SELECT 1 FROM categories WHERE id=?',(p.category_id,)).fetchone():raise HTTPException(422,'Invalid category.')
    try:
        cur=db.execute('INSERT INTO products(category_id,name,price_kobo,available,sort_order) VALUES(?,?,?,?,?)',(p.category_id,p.name.strip(),parse_price(p.price_naira),int(p.available),p.sort_order))
    except sqlite3.IntegrityError:raise HTTPException(409,'Product already exists in that category.')
    audit(db,'admin:'+str(user['id']),'product-created','product',cur.lastrowid)
    return {'id':cur.lastrowid}

@app.patch('/api/admin/products/{product_id}')
def edit_product(product_id:int,p:ProductUpdate,user=Depends(require_admin),db=Depends(get_db)):
    if not db.execute('SELECT 1 FROM products WHERE id=? AND archived=0',(product_id,)).fetchone():raise HTTPException(404,'Product not found.')
    if not db.execute('SELECT 1 FROM categories WHERE id=?',(p.category_id,)).fetchone():raise HTTPException(422,'Invalid category.')
    try:
        db.execute('UPDATE products SET name=?,category_id=?,price_kobo=?,available=?,sort_order=? WHERE id=?',(p.name.strip(),p.category_id,parse_price(p.price_naira),int(p.available),p.sort_order,product_id))
    except sqlite3.IntegrityError:raise HTTPException(409,'Product name already exists in that category.')
    audit(db,'admin:'+str(user['id']),'product-edited','product',product_id)
    return {'ok':True}

@app.post('/api/admin/products/{product_id}/image')
def upload_product_image(product_id:int,image:UploadFile=File(...),user=Depends(require_admin),db=Depends(get_db)):
    product=db.execute('SELECT image_filename FROM products WHERE id=? AND archived=0',(product_id,)).fetchone()
    if not product:raise HTTPException(404,'Product not found.')
    data=image.file.read(MAX_PRODUCT_IMAGE_BYTES+1)
    if not data:raise HTTPException(422,'Choose an image to upload.')
    if len(data)>MAX_PRODUCT_IMAGE_BYTES:raise HTTPException(413,'Image must be 5 MB or smaller.')
    extension=product_image_extension(data)
    filename=f'{secrets.token_hex(16)}.{extension}'
    temporary=PRODUCT_IMAGE_DIR/f'.{filename}.uploading'
    final=PRODUCT_IMAGE_DIR/filename
    try:
        temporary.write_bytes(data)
        temporary.replace(final)
        db.execute('UPDATE products SET image_filename=? WHERE id=?',(filename,product_id))
    except OSError as exc:
        remove_product_image(filename)
        raise HTTPException(500,'The image could not be saved. Please try again.') from exc
    finally:
        temporary.unlink(missing_ok=True)
        image.file.close()
    remove_product_image(product['image_filename'])
    audit(db,'admin:'+str(user['id']),'product-image-uploaded','product',product_id)
    return {'ok':True,'image_url':f'/product-images/{filename}'}

@app.delete('/api/admin/products/{product_id}/image')
def remove_assigned_product_image(product_id:int,user=Depends(require_admin),db=Depends(get_db)):
    product=db.execute('SELECT image_filename FROM products WHERE id=? AND archived=0',(product_id,)).fetchone()
    if not product:raise HTTPException(404,'Product not found.')
    db.execute('UPDATE products SET image_filename=NULL WHERE id=?',(product_id,))
    remove_product_image(product['image_filename'])
    audit(db,'admin:'+str(user['id']),'product-image-removed','product',product_id)
    return {'ok':True,'image_url':'/assets/image-not-available.svg'}

@app.delete('/api/admin/products/{product_id}')
def archive_product(product_id:int,user=Depends(require_admin),db=Depends(get_db)):
    db.execute('UPDATE products SET archived=1,available=0 WHERE id=?',(product_id,))
    audit(db,'admin:'+str(user['id']),'product-archived','product',product_id)
    return {'ok':True}

@app.get('/api/admin/staff')
def admin_staff(user=Depends(require_admin),db=Depends(get_db)):
    return [{'id':r['id'],'full_name':r['full_name'],'active':bool(r['active']),'created_at':r['created_at']} for r in db.execute('SELECT * FROM staff ORDER BY full_name')]

class StaffCreate(BaseModel):
    full_name:str=Field(min_length=2,max_length=100)
    pin:Optional[str]=None

def assign_pin(db,pin,except_staff=None):
    if pin is None:
        for _ in range(60):
            candidate=f'{secrets.randbelow(10000):04d}'
            found=db.execute('SELECT id FROM staff WHERE pin_fingerprint=?',(pin_fingerprint(candidate),)).fetchone()
            if not found or found['id']==except_staff:return candidate
        raise HTTPException(409,'Unable to issue a unique PIN. Try again.')
    if not valid_pin(pin):raise HTTPException(422,'PIN must be exactly four digits.')
    found=db.execute('SELECT id FROM staff WHERE pin_fingerprint=?',(pin_fingerprint(pin),)).fetchone()
    if found and found['id']!=except_staff:raise HTTPException(409,'PIN is already assigned. Choose another.')
    return pin

@app.post('/api/admin/staff')
def create_staff(p:StaffCreate,user=Depends(require_admin),db=Depends(get_db)):
    pin=assign_pin(db,p.pin)
    now=timestamp()
    try:cur=db.execute('INSERT INTO staff(full_name,pin_hash,pin_fingerprint,created_at,updated_at) VALUES(?,?,?,?,?)',(p.full_name.strip(),hash_secret(pin),pin_fingerprint(pin),now,now))
    except sqlite3.IntegrityError:raise HTTPException(409,'Staff name already exists.')
    audit(db,'admin:'+str(user['id']),'staff-created','staff',cur.lastrowid)
    return {'id':cur.lastrowid,'issued_pin':pin}

class ResetPin(BaseModel):pin:Optional[str]=None
@app.post('/api/admin/staff/{staff_id}/reset-pin')
def reset_pin(staff_id:int,p:ResetPin,user=Depends(require_admin),db=Depends(get_db)):
    if not db.execute('SELECT 1 FROM staff WHERE id=?',(staff_id,)).fetchone():raise HTTPException(404,'Staff not found.')
    pin=assign_pin(db,p.pin,staff_id)
    db.execute('UPDATE staff SET pin_hash=?,pin_fingerprint=?,updated_at=? WHERE id=?',(hash_secret(pin),pin_fingerprint(pin),timestamp(),staff_id))
    audit(db,'admin:'+str(user['id']),'pin-reset','staff',staff_id)
    return {'issued_pin':pin}

class StaffStatus(BaseModel):active:bool
@app.patch('/api/admin/staff/{staff_id}')
def set_staff_status(staff_id:int,p:StaffStatus,user=Depends(require_admin),db=Depends(get_db)):
    db.execute('UPDATE staff SET active=?,updated_at=? WHERE id=?',(int(p.active),timestamp(),staff_id))
    audit(db,'admin:'+str(user['id']),'staff-activated' if p.active else 'staff-deactivated','staff',staff_id)
    return {'ok':True}

@app.get('/api/admin/debts')
def admin_debts(q:str='',user=Depends(require_admin),db=Depends(get_db)):
    rows=[]
    for staff in db.execute('SELECT id FROM staff ORDER BY full_name'):
        account=staff_account(db,staff['id'])
        if not q or q.lower() in account['staff_name'].lower(): rows.append(account)
    total=sum(row['outstanding_kobo'] for row in rows)
    claims=db.execute("SELECT COUNT(*) FROM orders WHERE payment_status='claimed' AND fulfilment_status!='cancelled'").fetchone()[0]
    return {'rows':rows,'summary':{'outstanding_kobo':total,'staff_owing':sum(row['outstanding_kobo']>0 for row in rows),'payment_claims':claims,'verified_kobo':sum(row['verified_payments_kobo'] for row in rows),'settled_staff':sum(row['total_orders']>0 and row['outstanding_kobo']==0 for row in rows)}}

@app.get('/api/admin/debts/{staff_id}')
def admin_debt_detail(staff_id:int,user=Depends(require_admin),db=Depends(get_db)):
    account=staff_account(db,staff_id)
    payments=[]
    for payment in db.execute('SELECT * FROM payment_ledger WHERE staff_id=? ORDER BY verified_at DESC,id DESC',(staff_id,)):
        entry=dict(payment)
        entry['allocations']=[dict(row) for row in db.execute('SELECT pa.amount_kobo,o.reference FROM payment_allocations pa JOIN orders o ON o.id=pa.order_id WHERE pa.payment_id=? ORDER BY o.created_at,o.id',(payment['id'],))]
        payments.append(entry)
    account['payments']=payments
    return account

class DebtPayment(BaseModel):
    amount_naira:Optional[str]=None
    settle_all:bool=False
    order_id:Optional[int]=None
    notes:str=Field(default='',max_length=400)
    request_key:Optional[str]=Field(default=None,min_length=8,max_length=90)

@app.post('/api/admin/debts/{staff_id}/payments')
def confirm_debt_payment(staff_id:int,p:DebtPayment,user=Depends(require_admin),db=Depends(get_db)):
    db.execute('BEGIN IMMEDIATE')
    try:
        account=staff_account(db,staff_id)
        amount=account['outstanding_kobo'] if p.settle_all else parse_price(p.amount_naira)
        if amount is None: raise HTTPException(422,'Enter a payment amount or choose settle all.')
        payment_id,allocations,updated=record_payment(db,staff_id,amount,user['id'],p.notes,p.order_id,p.request_key)
        db.commit()
        return {'payment_id':payment_id,'allocations':[{'order_id':order_id,'amount_kobo':allocated} for order_id,allocated in allocations],'account':updated}
    except Exception: db.rollback();raise

def wallet_history(db,staff_id):
    return [dict(row) for row in db.execute('SELECT * FROM wallet_ledger WHERE staff_id=? ORDER BY id DESC LIMIT 100',(staff_id,))]

def credit_history(db,staff_id):
    return [dict(row) for row in db.execute('SELECT * FROM credit_ledger WHERE staff_id=? ORDER BY id DESC LIMIT 100',(staff_id,))]

def expire_wallet_funding_requests(db):
    """Decline unpaid funding requests once their transfer window ends."""
    now=timestamp()
    expired=db.execute("SELECT id,reference,staff_id FROM wallet_funding_requests WHERE status='awaiting_transfer' AND expires_at<=?",(now,)).fetchall()
    for funding in expired:
        db.execute("UPDATE wallet_funding_requests SET status='expired',expired_at=?,note=? WHERE id=?",(now,'Declined automatically: transfer was not confirmed before the deadline.',funding['id']))
        audit(db,'system','wallet-funding-expired','wallet_funding',funding['reference'],'Automatically declined after the funding deadline.')
    return len(expired)

async def wallet_funding_expiry_worker():
    """Keep transfer deadlines enforced even while the admin wallet page is closed."""
    while True:
        db=None
        try:
            db=connect()
            db.execute('BEGIN IMMEDIATE')
            expire_wallet_funding_requests(db)
            db.commit()
        except Exception:
            if db:
                db.rollback()
            logging.getLogger(__name__).exception('Could not expire wallet-funding requests')
        finally:
            if db:
                db.close()
        await asyncio.sleep(60)

@app.get('/api/admin/wallets')
def admin_wallets(user=Depends(require_admin),db=Depends(get_db)):
    expire_wallet_funding_requests(db)
    features=payment_features(db)
    rows=[]
    for staff in db.execute('SELECT id,full_name,active FROM staff ORDER BY full_name'):
        rows.append({'staff_id':staff['id'],'staff_name':staff['full_name'],'active':bool(staff['active']),
            'wallet_balance_kobo':wallet_balance_kobo(db,staff['id']),'credit':credit_account(db,staff['id'])})
    pending=[dict(row) for row in db.execute("SELECT r.*,s.full_name staff_name FROM wallet_funding_requests r JOIN staff s ON s.id=r.staff_id WHERE r.status='awaiting_transfer' ORDER BY r.id DESC LIMIT 100")]
    visible_since=(datetime.now(timezone.utc)-timedelta(hours=5)).isoformat(timespec='seconds')
    declined=[dict(row) for row in db.execute("SELECT r.*,s.full_name staff_name FROM wallet_funding_requests r JOIN staff s ON s.id=r.staff_id WHERE r.status='expired' AND r.expired_at>=? ORDER BY r.expired_at DESC,r.id DESC LIMIT 25",(visible_since,))]
    return {'features':features,'rows':rows,'pending_funding':pending,'declined_funding':declined}

class AdminWalletCredit(BaseModel):
    amount_naira:str=Field(min_length=1,max_length=20)
    note:str=Field(default='',max_length=400)
    request_key:str=Field(min_length=8,max_length=90)

@app.post('/api/admin/wallets/{staff_id}/credit-balance')
def credit_wallet_balance(staff_id:int,p:AdminWalletCredit,user=Depends(require_admin),db=Depends(get_db)):
    """Add a promotional or goodwill credit without changing order debt."""
    amount=parse_price(p.amount_naira)
    if amount is None or amount<=0:
        raise HTTPException(422,'Enter a positive wallet credit amount.')
    note=p.note.strip() or 'Administrator wallet credit'
    db.execute('BEGIN IMMEDIATE')
    try:
        if not db.execute('SELECT 1 FROM staff WHERE id=?',(staff_id,)).fetchone():
            raise HTTPException(404,'Staff member not found.')
        existing=db.execute('SELECT id FROM wallet_ledger WHERE request_key=?',(p.request_key,)).fetchone()
        if existing:
            db.commit()
            return {'ok':True,'idempotent':True,'wallet_balance_kobo':wallet_balance_kobo(db,staff_id)}
        db.execute('INSERT INTO wallet_ledger(staff_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?)',(
            staff_id,amount,'admin_adjustment',p.request_key,note,f'admin:{user["id"]}',timestamp()))
        audit(db,f'admin:{user["id"]}','wallet-credited','staff',staff_id,json.dumps({'amount_kobo':amount,'note':note},separators=(',',':')))
        db.commit()
        return {'ok':True,'idempotent':False,'wallet_balance_kobo':wallet_balance_kobo(db,staff_id)}
    except Exception:
        db.rollback()
        raise

class PaystackProfileEdit(BaseModel):
    email:str=Field(min_length=5,max_length=160)
    phone:str=Field(min_length=7,max_length=30)
    consent:bool=False

@app.put('/api/admin/wallets/{staff_id}/paystack-profile')
def set_paystack_profile(staff_id:int,p:PaystackProfileEdit,user=Depends(require_admin),db=Depends(get_db)):
    raise HTTPException(410,'Dedicated virtual accounts are not used by this application.')
    if not payment_features(db)['advanced_payments_enabled']:
        raise HTTPException(409,'Enable wallet & credit payments in Settings before saving payment profiles.')
    email=p.email.strip().lower()
    phone=re.sub(r'[^0-9+]','',p.phone.strip())
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email):raise HTTPException(422,'Enter a valid staff email address.')
    if not re.fullmatch(r'\+?[0-9]{7,20}',phone):raise HTTPException(422,'Enter a valid staff phone number.')
    staff=db.execute('SELECT * FROM staff WHERE id=?',(staff_id,)).fetchone()
    if not staff:raise HTTPException(404,'Staff member not found.')
    duplicate=db.execute('SELECT id FROM staff WHERE lower(payment_email)=? AND id!=?',(email,staff_id)).fetchone()
    if duplicate:raise HTTPException(409,'That payment email is already assigned to another staff member.')
    account=paystack_account(db,staff_id)
    if account and account['status']=='active':
        if email!=str(staff['payment_email'] or '').lower():
            raise HTTPException(409,'The email for an active Paystack account cannot be changed here.')
        if account.get('customer_code'):
            names=staff['full_name'].strip().split(maxsplit=1)
            paystack_api(db,'/customer/'+quote(account['customer_code'],safe=''),{'first_name':names[0],'last_name':names[1] if len(names)>1 else names[0],'phone':phone},method='PUT')
    consent_at=timestamp() if p.consent else None
    db.execute('UPDATE staff SET payment_email=?,payment_phone=?,payment_consent_at=? WHERE id=?',(email,phone,consent_at,staff_id))
    if not p.consent:
        db.execute("UPDATE paystack_virtual_accounts SET status='disabled',updated_at=? WHERE staff_id=?",(timestamp(),staff_id))
    audit(db,f'admin:{user["id"]}','paystack-profile-updated','staff',staff_id,'Customer consent recorded' if p.consent else 'Customer consent withdrawn')
    return {'ok':True,'payment_email':email,'payment_phone':phone,'payment_consent_at':consent_at}

@app.post('/api/admin/wallets/{staff_id}/paystack-account')
def create_paystack_account(staff_id:int,user=Depends(require_admin),db=Depends(get_db)):
    raise HTTPException(410,'Dedicated virtual accounts are not used by this application.')
    values=settings(db)
    if values.get('payment_provider')!='paystack':raise HTTPException(409,'Select Paystack in Admin Settings first.')
    staff=db.execute('SELECT * FROM staff WHERE id=?',(staff_id,)).fetchone()
    if not staff:raise HTTPException(404,'Staff member not found.')
    if not staff['payment_email'] or not staff['payment_phone'] or not staff['payment_consent_at']:
        raise HTTPException(422,'Save the staff email, phone number, and recorded consent first.')
    existing=paystack_account(db,staff_id)
    if existing and existing['status']=='active':return {'ok':True,'account':existing,'message':'Dedicated account already active.'}
    names=staff['full_name'].strip().split(maxsplit=1)
    first,last=names[0],names[1] if len(names)>1 else names[0]
    now=timestamp()
    db.execute('INSERT INTO paystack_virtual_accounts(staff_id,status,created_at,updated_at) VALUES(?,?,?,?) ON CONFLICT(staff_id) DO UPDATE SET status=excluded.status,error_message=\'\',updated_at=excluded.updated_at',(
        staff_id,'pending',now,now))
    try:
        account=paystack_api(db,'/dedicated_account/assign',{'email':staff['payment_email'],'first_name':first,'last_name':last,'phone':staff['payment_phone'],'preferred_bank':values.get('paystack_preferred_bank','wema-bank'),'country':'NG'})
    except HTTPException as exc:
        db.execute('UPDATE paystack_virtual_accounts SET status=?,error_message=?,updated_at=? WHERE staff_id=?',('failed',str(exc.detail)[:400],timestamp(),staff_id))
        raise
    # Some account categories complete synchronously; asynchronous assignment is
    # completed by the signed dedicatedaccount.assign.success webhook below.
    number=account.get('account_number')
    if number:
        bank=account.get('bank') or {}
        db.execute('UPDATE paystack_virtual_accounts SET customer_code=?,account_number=?,account_name=?,bank_name=?,provider_slug=?,status=?,updated_at=? WHERE staff_id=?',(
            (account.get('customer') or {}).get('customer_code'),str(number),account.get('account_name',''),bank.get('name',''),bank.get('slug',''), 'active',timestamp(),staff_id))
    audit(db,f'admin:{user["id"]}','paystack-account-requested','staff',staff_id)
    return {'ok':True,'status':'active' if number else 'pending','message':'Dedicated account request submitted. Paystack may complete assignment by webhook.'}

class CreditFacilityEdit(BaseModel):
    limit_naira:str=Field(default='0',max_length=20)
    active:bool=False
    repayment_days:int=Field(default=7,ge=1,le=365)

@app.put('/api/admin/wallets/{staff_id}/credit')
def set_credit_facility(staff_id:int,p:CreditFacilityEdit,user=Depends(require_admin),db=Depends(get_db)):
    if not payment_features(db)['credit_enabled']:
        raise HTTPException(409,'Enable Buy Now, Pay Later in Settings before setting individual credit limits.')
    if not db.execute('SELECT 1 FROM staff WHERE id=?',(staff_id,)).fetchone():raise HTTPException(404,'Staff member not found.')
    limit=parse_price(p.limit_naira)
    if limit is None:limit=0
    if limit<credit_account(db,staff_id)['debt_kobo']:
        raise HTTPException(409,'The credit limit cannot be below the customer’s current credit debt.')
    db.execute('INSERT INTO credit_facilities(staff_id,limit_kobo,active,repayment_days,updated_by,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(staff_id) DO UPDATE SET limit_kobo=excluded.limit_kobo,active=excluded.active,repayment_days=excluded.repayment_days,updated_by=excluded.updated_by,updated_at=excluded.updated_at',(
        staff_id,limit,int(p.active),p.repayment_days,user['id'],timestamp()))
    audit(db,f'admin:{user["id"]}','credit-facility-updated','staff',staff_id,json.dumps({'limit_kobo':limit,'active':p.active},separators=(',',':')))
    return credit_account(db,staff_id)

class CreditRepayment(BaseModel):
    amount_naira:str=Field(min_length=1,max_length=20)
    note:str=Field(default='',max_length=400)
    request_key:str=Field(min_length=8,max_length=90)

@app.post('/api/admin/wallets/{staff_id}/credit-repayments')
def confirm_credit_repayment(staff_id:int,p:CreditRepayment,user=Depends(require_admin),db=Depends(get_db)):
    db.execute('BEGIN IMMEDIATE')
    try:
        credit=credit_account(db,staff_id)
        amount=parse_price(p.amount_naira)
        if amount is None or amount<=0 or amount>credit['debt_kobo']:
            raise HTTPException(422,'Repayment must be greater than zero and no more than the credit debt.')
        existing=db.execute('SELECT id FROM credit_ledger WHERE request_key=?',(p.request_key,)).fetchone()
        if existing:raise HTTPException(409,'This repayment was already recorded.')
        db.execute('INSERT INTO credit_ledger(staff_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?)',(
            staff_id,-amount,'repayment',p.request_key,p.note.strip(),f'admin:{user["id"]}',timestamp()))
        audit(db,f'admin:{user["id"]}','credit-repayment-recorded','staff',staff_id,json.dumps({'amount_kobo':amount},separators=(',',':')))
        db.commit();return credit_account(db,staff_id)
    except Exception: db.rollback();raise

class FundingConfirmation(BaseModel):
    note:str=Field(default='',max_length=400)

@app.post('/api/admin/wallet-funding/{reference}/confirm')
def confirm_wallet_funding(reference:str,p:FundingConfirmation,user=Depends(require_admin),db=Depends(get_db)):
    require_financial_approver(db,user,'wallet_funding_approver_ids','confirm wallet funding')
    db.execute('BEGIN IMMEDIATE')
    try:
        funding=db.execute('SELECT * FROM wallet_funding_requests WHERE reference=?',(reference,)).fetchone()
        if not funding:raise HTTPException(404,'Funding request not found.')
        if funding['status']!='awaiting_transfer':raise HTTPException(409,'This funding request is no longer awaiting confirmation.')
        if funding['expires_at']<=timestamp():
            db.execute("UPDATE wallet_funding_requests SET status='expired',expired_at=?,note=? WHERE id=?",(timestamp(),'Declined automatically: transfer was not confirmed before the deadline.',funding['id']))
            audit(db,'system','wallet-funding-expired','wallet_funding',funding['reference'],'Automatically declined after the funding deadline.')
            db.commit()
            raise HTTPException(409,'The 30-minute funding window has expired. Create a new request.')
        # A confirmed top-up first pays the customer's oldest outstanding
        # orders. Only the remainder becomes spendable wallet money. This
        # keeps the debt and wallet ledgers independent and fully auditable.
        wallet_credit=funding['wallet_credit_kobo']
        outstanding=staff_account(db,funding['staff_id'])['outstanding_kobo']
        debt_applied=min(wallet_credit,outstanding)
        allocations=[]
        if debt_applied:
            _,allocations,_=record_payment(
                db,funding['staff_id'],debt_applied,user['id'],
                p.note.strip() or f'Wallet funding {funding["reference"]} applied to outstanding orders',
                request_key=f'funding:{funding["reference"]}:debt')
        wallet_credited=wallet_credit-debt_applied
        now=timestamp()
        if wallet_credited:
            db.execute('INSERT INTO wallet_ledger(staff_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?)',(
                funding['staff_id'],wallet_credited,'top_up',f'funding:{funding["reference"]}:wallet',p.note.strip() or f'Confirmed transfer {funding["reference"]}',f'admin:{user["id"]}',now))
        db.execute("UPDATE wallet_funding_requests SET status='confirmed',confirmed_at=?,confirmed_by=?,note=? WHERE id=?",(now,user['id'],p.note.strip(),funding['id']))
        audit(db,f'admin:{user["id"]}','wallet-funding-confirmed','wallet_funding',funding['reference'],json.dumps({'amount_kobo':funding['amount_kobo'],'debt_applied_kobo':debt_applied,'wallet_credited_kobo':wallet_credited},separators=(',',':')))
        db.commit();return {'ok':True,'wallet_balance_kobo':wallet_balance_kobo(db,funding['staff_id']),'debt_applied_kobo':debt_applied,'wallet_credited_kobo':wallet_credited,'allocations':[{'order_id':order_id,'amount_kobo':amount} for order_id,amount in allocations]}
    except Exception: db.rollback();raise

class RefundRequest(BaseModel):
    reason:str=Field(default='',max_length=400)

class UnavailableItemRefund(BaseModel):
    amount_naira:str=Field(min_length=1,max_length=20)
    reason:str=Field(default='',max_length=400)

@app.post('/api/admin/orders/{order_id}/refund-to-wallet')
def refund_order_to_wallet(order_id:int,p:RefundRequest,user=Depends(require_admin),db=Depends(get_db)):
    require_financial_approver(db,user,'wallet_refund_approver_ids','approve wallet refunds')
    db.execute('BEGIN IMMEDIATE')
    try:
        order=db.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
        if not order:raise HTTPException(404,'Order not found.')
        if order['fulfilment_status']=='collected':raise HTTPException(409,'Collected orders require a separate settlement review.')
        funding=order_funding(db,order_id)
        if funding['manual_kobo']:
            raise HTTPException(409,'This order contains a manual bank-transfer payment. Refund that transfer outside the app before cancelling it.')
        if funding['wallet_kobo']<=0 and funding['credit_kobo']<=0:
            raise HTTPException(409,'There is no wallet or credit payment left to refund.')
        now=timestamp()
        if funding['wallet_kobo']>0:
            db.execute('INSERT INTO wallet_ledger(staff_id,order_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)',(
                order['staff_id'],order_id,funding['wallet_kobo'],'refund',f'refund:{order_id}:wallet',p.reason.strip() or f'Refund for {order["reference"]}',f'admin:{user["id"]}',now))
        if funding['credit_kobo']>0:
            db.execute('INSERT INTO credit_ledger(staff_id,order_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)',(
                order['staff_id'],order_id,-funding['credit_kobo'],'refund',f'refund:{order_id}:credit',p.reason.strip() or f'Credit reversal for {order["reference"]}',f'admin:{user["id"]}',now))
        db.execute("UPDATE orders SET fulfilment_status='cancelled',updated_at=? WHERE id=?",(now,order_id))
        audit(db,f'admin:{user["id"]}','order-refunded-to-wallet','order',order_id,p.reason)
        db.commit();return {'ok':True,'wallet_balance_kobo':wallet_balance_kobo(db,order['staff_id']),'credit':credit_account(db,order['staff_id'])}
    except Exception: db.rollback();raise

@app.post('/api/admin/orders/{order_id}/unavailable-item-refund')
def refund_unavailable_item_to_wallet(order_id:int,p:UnavailableItemRefund,user=Depends(require_admin),db=Depends(get_db)):
    """Credit a partial or full unavailable-item refund without cancelling the order."""
    require_financial_approver(db,user,'wallet_refund_approver_ids','approve wallet refunds')
    amount=parse_price(p.amount_naira)
    if amount is None or amount<=0:raise HTTPException(422,'Enter a positive refund amount.')
    db.execute('BEGIN IMMEDIATE')
    try:
        order=db.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
        if not order:raise HTTPException(404,'Order not found.')
        if order['fulfilment_status'] in ('cancelled','collected'):
            raise HTTPException(409,'Unavailable-item wallet credit is only available before an order is collected or cancelled.')
        already_credited=db.execute("SELECT COALESCE(SUM(amount_kobo),0) FROM wallet_ledger WHERE order_id=? AND entry_type='refund'",(order_id,)).fetchone()[0]
        available=max(0,min(order['total_kobo'],order_funding(db,order_id)['paid_kobo'])-already_credited)
        if amount>available:raise HTTPException(422,f'The maximum wallet credit remaining for this order is ₦{available / 100:,.2f}.')
        now=timestamp()
        db.execute('INSERT INTO wallet_ledger(staff_id,order_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)',(
            order['staff_id'],order_id,amount,'refund',f'unavailable-refund:{order_id}:{secrets.token_hex(6)}',p.reason.strip() or f'Unavailable item refund for {order["reference"]}',f'admin:{user["id"]}',now))
        audit(db,f'admin:{user["id"]}','unavailable-item-refunded-to-wallet','order',order_id,json.dumps({'amount_kobo':amount,'reason':p.reason.strip()},separators=(',',':')))
        db.commit()
        return {'ok':True,'wallet_balance_kobo':wallet_balance_kobo(db,order['staff_id']),'refunded_kobo':amount,'wallet_refundable_kobo':available-amount}
    except Exception:db.rollback();raise

@app.get('/api/admin/sessions')
def sessions(user=Depends(require_admin),db=Depends(get_db)):
    return [dict(r) for r in db.execute('SELECT * FROM order_sessions ORDER BY id DESC LIMIT 100')]

class NewSession(BaseModel):
    closes_at:Optional[str]=None
    notes:str=Field(default='',max_length=250)

def validate_deadline(value):
    if not value:return None
    try:
        dt=datetime.fromisoformat(value.replace('Z','+00:00'))
        if dt.tzinfo is None:raise ValueError()
        normalized=dt.astimezone(timezone.utc)
        if normalized<=datetime.now(timezone.utc):raise ValueError()
        return normalized.isoformat(timespec='seconds')
    except ValueError:raise HTTPException(422,'Closing time must be a future date and include its time zone.')

@app.post('/api/admin/sessions')
def create_session(p:NewSession,user=Depends(require_admin),db=Depends(get_db)):
    db.execute('BEGIN IMMEDIATE')
    try:
        db.execute("UPDATE order_sessions SET status='closed' WHERE status='open'")
        now=timestamp()
        cur=db.execute('INSERT INTO order_sessions(session_date,status,closes_at,notes,created_at) VALUES(?,?,?,?,?)',(lagos_date(),'open',validate_deadline(p.closes_at),p.notes.strip(),now))
        audit(db,'admin:'+str(user['id']),'session-created','session',cur.lastrowid)
        db.commit();return {'id':cur.lastrowid}
    except Exception:db.rollback();raise

class SessionUpdate(BaseModel):
    status:str
    closes_at:Optional[str]=None
@app.patch('/api/admin/sessions/{session_id}')
def update_session(session_id:int,p:SessionUpdate,user=Depends(require_admin),db=Depends(get_db)):
    if p.status not in ('open','closed'):raise HTTPException(422,'Invalid session status.')
    if not db.execute('SELECT 1 FROM order_sessions WHERE id=?',(session_id,)).fetchone():raise HTTPException(404,'Session not found.')
    if p.status=='open':
        latest=current_session(db)
        if latest and latest['id']!=session_id:raise HTTPException(409,'Only the latest session can be reopened.')
        active=get_open_session(db)
        if active and active['id']!=session_id:raise HTTPException(409,'Close the active session first.')
    deadline=validate_deadline(p.closes_at) if p.status=='open' and p.closes_at else None
    db.execute('UPDATE order_sessions SET status=?,closes_at=? WHERE id=?',(p.status,deadline,session_id))
    audit(db,'admin:'+str(user['id']),'session-'+p.status,'session',session_id)
    return {'ok':True}

@app.get('/api/admin/settings')
def get_settings(user=Depends(require_admin),db=Depends(get_db)):
    return admin_settings(db)

class SettingsEdit(BaseModel):
    bank_name:str=Field(default='',max_length=100)
    account_name:str=Field(default='',max_length=120)
    account_number:str=Field(default='',max_length=30)
    payment_instructions:str=Field(default='',max_length=500)
    app_subtitle:str=Field(default='Order. Pay. Enjoy.',max_length=120)
    announcement_text:str=Field(default='',max_length=600)
    announcement_enabled:bool=False
    transfer_checkout_enabled:bool=True
    advanced_payments_enabled:bool=False
    wallet_enabled:bool=False
    wallet_funding_enabled:bool=False
    wallet_checkout_enabled:bool=False
    credit_enabled:bool=False
    credit_checkout_enabled:bool=False
    payment_window_minutes:int=Field(default=30,ge=1,le=120)
    paystack_checkout_enabled:bool=False
    paystack_mode:str=Field(default='test',pattern='^(test|live)$')
    paystack_secret_key:str=Field(default='',max_length=200)
    clear_paystack_secret:bool=False
    wallet_funding_approver_ids:list[int]=Field(default_factory=list,max_length=50)
    wallet_refund_approver_ids:list[int]=Field(default_factory=list,max_length=50)
@app.put('/api/admin/settings')
def set_settings(p:SettingsEdit,user=Depends(require_admin),db=Depends(get_db)):
    supplied_secret=p.paystack_secret_key.strip()
    if supplied_secret and p.clear_paystack_secret:
        raise HTTPException(422,'Enter a new Paystack secret or remove the saved one, not both.')
    active_secret=supplied_secret or ('' if p.clear_paystack_secret else paystack_secret(db))
    if p.paystack_checkout_enabled and not active_secret:
        raise HTTPException(422,'Enter and save a Paystack secret key before enabling Checkout.')
    admin_ids={row['id'] for row in db.execute('SELECT id FROM admins')}
    approvals={}
    for key,values in (('wallet_funding_approver_ids',p.wallet_funding_approver_ids),('wallet_refund_approver_ids',p.wallet_refund_approver_ids)):
        clean=sorted({int(value) for value in values})
        if not set(clean).issubset(admin_ids):raise HTTPException(422,'Choose valid administrator approvers.')
        approvals[key]=clean
    payload=p.model_dump(exclude={'wallet_funding_approver_ids','wallet_refund_approver_ids','paystack_secret_key','clear_paystack_secret'})
    for key,value in payload.items():
        value='1' if value is True else '0' if value is False else str(value).strip()
        db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,value))
    for key,clean in approvals.items():
        db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,json.dumps(clean,separators=(',',':'))))
    if supplied_secret or p.clear_paystack_secret:
        set_secure_setting(db,'paystack_secret_key',supplied_secret)
    paystack.configure(active_secret)
    audit(db,'admin:'+str(user['id']),'settings-updated','settings','app')
    return {'ok':True,'paystack_checkout_configured':bool(active_secret)}

class ChangePassword(BaseModel):
    current_password:str
    new_password:str=Field(min_length=12,max_length=128)
@app.post('/api/admin/change-password')
def change_password(p:ChangePassword,user=Depends(require_admin),db=Depends(get_db)):
    adm=db.execute('SELECT * FROM admins WHERE id=?',(user['id'],)).fetchone()
    if not verify_secret(p.current_password,adm['password_hash']):raise HTTPException(401,'Current password is incorrect.')
    db.execute('UPDATE admins SET password_hash=? WHERE id=?',(hash_secret(p.new_password),user['id']))
    db.execute('DELETE FROM admin_sessions WHERE admin_id=? AND csrf!=?',(user['id'],user['csrf']))
    audit(db,'admin:'+str(user['id']),'password-changed','admin',user['id'])
    return {'ok':True}

@app.get('/api/admin/reports/{kind}.pdf')
def download_report(kind:str,session_id:Optional[int]=None,start:Optional[str]=None,end:Optional[str]=None,payment_status:Optional[str]=None,fulfilment_status:str='active',staff_id:Optional[int]=None,user=Depends(require_admin),db=Depends(get_db)):
    if kind not in ('orders','shopping','debts','statement'):raise HTTPException(404,'Invalid report type.')
    if kind=='statement' and staff_id is None:raise HTTPException(422,'Choose a staff member for an individual debt statement.')
    if payment_status not in (None,'unpaid','claimed','verified'):raise HTTPException(422,'Invalid payment filter.')
    if fulfilment_status not in ('active','all','submitted','preparing','ready','collected','cancelled'):raise HTTPException(422,'Invalid fulfilment filter.')
    from app.reports import generate_report
    if kind in ('debts','statement'):
        from app.reports import generate_debt_report
        binary,filename=generate_debt_report(db,staff_id if kind=='statement' else None)
    else: binary,filename=generate_report(db,kind,session_id,start,end,payment_status,fulfilment_status)
    return StreamingResponse(iter([binary]),media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{filename}"'})

@app.get('/api/admin/audit')
def audit_records(page:int=1,user=Depends(require_admin),db=Depends(get_db)):
    page=max(1,page)
    return [dict(r) for r in db.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 50 OFFSET ?',((page-1)*50,))]

@app.post('/api/payments/paystack/webhook')
async def paystack_webhook(request:Request):
    """Accept only Paystack-signed DVA events and make credits idempotent."""
    return Response('Webhooks are not enabled for this LAN installation.',status_code=410)
    raw=await request.body()
    db=connect()
    try:
        secret=secure_setting(db,'paystack_secret_key')
        signature=request.headers.get('x-paystack-signature','')
        expected=hmac.new(secret.encode('utf-8'),raw,hashlib.sha512).hexdigest() if secret else ''
        if not secret or not signature or not hmac.compare_digest(expected,signature):
            return Response('Invalid Paystack signature',status_code=401)
        try:event=json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError,json.JSONDecodeError):return Response('Invalid payload',status_code=400)
        kind=event.get('event','')
        data=event.get('data') or {}
        db.execute('BEGIN IMMEDIATE')
        if kind=='dedicatedaccount.assign.success':
            email=str(data.get('email') or (data.get('customer') or {}).get('email') or '').strip().lower()
            account=data.get('dedicated_account') or data.get('account') or data
            number=str(account.get('account_number') or '')
            staff=db.execute('SELECT id FROM staff WHERE lower(payment_email)=?',(email,)).fetchone()
            if staff and number:
                bank=account.get('bank') or {}
                db.execute('INSERT INTO paystack_virtual_accounts(staff_id,customer_code,account_number,account_name,bank_name,provider_slug,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(staff_id) DO UPDATE SET customer_code=excluded.customer_code,account_number=excluded.account_number,account_name=excluded.account_name,bank_name=excluded.bank_name,provider_slug=excluded.provider_slug,status=excluded.status,error_message=\'\',updated_at=excluded.updated_at',(
                    staff['id'],(data.get('customer') or {}).get('customer_code') or data.get('customer_code'),number,account.get('account_name',''),bank.get('name',''),bank.get('slug',''),'active',timestamp(),timestamp()))
                audit(db,'paystack','paystack-account-active','staff',staff['id'])
        elif kind=='dedicatedaccount.assign.failed':
            email=str(data.get('email') or '').strip().lower()
            staff=db.execute('SELECT id FROM staff WHERE lower(payment_email)=?',(email,)).fetchone()
            if staff:
                db.execute('UPDATE paystack_virtual_accounts SET status=?,error_message=?,updated_at=? WHERE staff_id=?',('failed',str(data.get('reason','Paystack account assignment failed.'))[:400],timestamp(),staff['id']))
                audit(db,'paystack','paystack-account-failed','staff',staff['id'])
        elif kind=='charge.success':
            reference=str(data.get('reference') or '')
            authorization=data.get('authorization') or {}
            account_number=str(authorization.get('receiver_bank_account_number') or '')
            amount=data.get('amount')
            if reference and account_number and isinstance(amount,int):
                already=db.execute('SELECT 1 FROM wallet_ledger WHERE request_key=?',(f'paystack:{reference}',)).fetchone()
                dva=db.execute("SELECT dva.staff_id FROM paystack_virtual_accounts dva JOIN staff s ON s.id=dva.staff_id WHERE dva.account_number=? AND dva.status='active' AND s.payment_consent_at IS NOT NULL",(account_number,)).fetchone()
                funding=db.execute("SELECT * FROM wallet_funding_requests WHERE staff_id=? AND amount_kobo=? AND status='awaiting_transfer' AND expires_at>? ORDER BY id LIMIT 1",(dva['staff_id'],amount,timestamp())).fetchone() if dva and not already else None
                if funding:
                    now=timestamp()
                    db.execute('INSERT INTO wallet_ledger(staff_id,amount_kobo,entry_type,request_key,note,created_by,created_at) VALUES(?,?,?,?,?,?,?)',(
                        funding['staff_id'],funding['wallet_credit_kobo'],'top_up',f'paystack:{reference}',f'Paystack confirmed transfer {reference}','paystack',now))
                    db.execute("UPDATE wallet_funding_requests SET status='confirmed',confirmed_at=?,note=? WHERE id=?",(now,f'Paystack reference {reference}',funding['id']))
                    audit(db,'paystack','wallet-funding-auto-confirmed','wallet_funding',funding['reference'],json.dumps({'amount_kobo':amount,'paystack_reference':reference},separators=(',',':')))
        db.commit()
        return Response(status_code=200)
    except Exception:
        db.rollback()
        logging.getLogger(__name__).exception('Paystack webhook processing failed')
        return Response('Webhook processing failed',status_code=500)
    finally:db.close()

@app.get('/{route:path}',include_in_schema=False)
def webapp(route:str):
    if route.startswith('api/') or route.startswith('assets/'):
        raise HTTPException(404)
    return FileResponse(ROOT/'web'/'index.html',media_type='text/html')
