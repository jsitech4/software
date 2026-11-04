"""SQLite connection, idempotent setup and initial unpriced catalogue."""
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from app.config import DB_FILE

SEED={
'Drinks':['Pepsi','7Up','Teem','Fanta','Coca-Cola','American Cola','Maltina','Zobo','Nutrimilk','Table Water'],
'Snacks':['Buns','Egg Buns','Chin Chin','Plantain'],
'Biscuits':['Fab','Coaster','Top','Shortbread','Munchit'],
'Others':[]}

def connect():
    conn=sqlite3.connect(str(DB_FILE), timeout=15, isolation_level=None)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA busy_timeout=15000')
    return conn

def initialize():
    db=connect()
    # Keep upgrades explicit.  The initial CREATE statements remain idempotent so
    # installations from earlier preview builds are brought up safely as well.
    db.execute('CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)')
    db.executescript('''
    CREATE TABLE IF NOT EXISTS admins (id INTEGER PRIMARY KEY,username TEXT NOT NULL UNIQUE,password_hash TEXT NOT NULL,created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS admin_sessions(token_hash TEXT PRIMARY KEY,admin_id INTEGER NOT NULL REFERENCES admins(id) ON DELETE CASCADE,csrf TEXT NOT NULL,expires_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS buyer_sessions(token_hash TEXT PRIMARY KEY,staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,expires_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS staff (id INTEGER PRIMARY KEY,full_name TEXT NOT NULL COLLATE NOCASE UNIQUE,pin_hash TEXT NOT NULL,pin_fingerprint TEXT NOT NULL UNIQUE,active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE,sort_order INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY,category_id INTEGER NOT NULL REFERENCES categories(id),name TEXT NOT NULL,price_kobo INTEGER CHECK(price_kobo IS NULL OR price_kobo>=0),available INTEGER NOT NULL DEFAULT 1,sort_order INTEGER NOT NULL DEFAULT 0,archived INTEGER NOT NULL DEFAULT 0,UNIQUE(category_id,name));
    CREATE TABLE IF NOT EXISTS order_sessions (id INTEGER PRIMARY KEY,session_date TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('open','closed')),closes_at TEXT,notes TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY,reference TEXT NOT NULL UNIQUE,session_id INTEGER NOT NULL REFERENCES order_sessions(id),staff_id INTEGER NOT NULL REFERENCES staff(id),request_key TEXT NOT NULL UNIQUE,total_kobo INTEGER NOT NULL,payment_status TEXT NOT NULL CHECK(payment_status IN ('unpaid','claimed','verified')),fulfilment_status TEXT NOT NULL CHECK(fulfilment_status IN ('submitted','preparing','ready','collected','cancelled')),notes TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL,verified_at TEXT,verified_by INTEGER REFERENCES admins(id));
    CREATE UNIQUE INDEX IF NOT EXISTS idx_one_active_order ON orders(session_id,staff_id) WHERE fulfilment_status!='cancelled';
    CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);
    CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY,order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,product_id INTEGER REFERENCES products(id),name_snapshot TEXT NOT NULL,unit_kobo INTEGER NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>0),line_kobo INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY,actor TEXT NOT NULL,action TEXT NOT NULL,entity TEXT NOT NULL,entity_id TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL);
    ''')
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=1').fetchone():
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(1,timestamp()))
    # Version 2 preserves an immutable before-image whenever an administrator
    # amends an order.  It is deliberately separate from the compact audit log
    # so historic line-item snapshots can be reviewed without changing orders.
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=2').fetchone():
        db.execute('''CREATE TABLE IF NOT EXISTS order_revisions (
            id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL REFERENCES orders(id),
            actor TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            snapshot_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_order_revisions_order ON order_revisions(order_id,id DESC)')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(2,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=3').fetchone():
        # A seller amendment of a verified order remains seller-controlled until
        # the revised amount is verified; staff must not undo that safeguard.
        db.execute('ALTER TABLE orders ADD COLUMN payment_reverification_required INTEGER NOT NULL DEFAULT 0')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(3,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=4').fetchone():
        # Debt is derived from immutable purchases less ledger allocations.  No
        # editable balance is stored, so a new session can never double-count it.
        db.executescript('''
        CREATE TABLE payment_ledger (
            id INTEGER PRIMARY KEY,
            staff_id INTEGER NOT NULL REFERENCES staff(id),
            amount_kobo INTEGER NOT NULL CHECK(amount_kobo>0),
            source_order_id INTEGER REFERENCES orders(id),
            verified_by INTEGER NOT NULL REFERENCES admins(id),
            verified_at TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            UNIQUE(source_order_id)
        );
        CREATE TABLE payment_allocations (
            id INTEGER PRIMARY KEY,
            payment_id INTEGER NOT NULL REFERENCES payment_ledger(id) ON DELETE RESTRICT,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
            amount_kobo INTEGER NOT NULL CHECK(amount_kobo>0),
            UNIQUE(payment_id,order_id)
        );
        CREATE INDEX idx_payment_ledger_staff ON payment_ledger(staff_id,verified_at DESC);
        CREATE INDEX idx_payment_allocations_order ON payment_allocations(order_id);
        ''')
        # Previous releases represented a full confirmed order using only its
        # status. Convert those records once so they retain their settled state.
        verified=db.execute("SELECT id,staff_id,total_kobo,verified_by,verified_at,created_at FROM orders WHERE payment_status='verified'").fetchall()
        for order in verified:
            if not order['verified_by']:
                continue
            cur=db.execute('INSERT INTO payment_ledger(staff_id,amount_kobo,source_order_id,verified_by,verified_at,notes,created_at) VALUES(?,?,?,?,?,?,?)',(
                order['staff_id'],order['total_kobo'],order['id'],order['verified_by'],order['verified_at'] or order['created_at'],'Migrated confirmed order payment',order['created_at']))
            db.execute('INSERT INTO payment_allocations(payment_id,order_id,amount_kobo) VALUES(?,?,?)',(cur.lastrowid,order['id'],order['total_kobo']))
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(4,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=5').fetchone():
        db.execute('ALTER TABLE payment_ledger ADD COLUMN request_key TEXT')
        db.execute('CREATE UNIQUE INDEX idx_payment_ledger_request_key ON payment_ledger(request_key) WHERE request_key IS NOT NULL')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(5,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=6').fetchone():
        # Keep the image reference with the product; files themselves live in
        # the persistent data directory rather than inside the deployed source.
        db.execute('ALTER TABLE products ADD COLUMN image_filename TEXT')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(6,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=7').fetchone():
        # Some early installations predate the order-note field. CREATE TABLE
        # IF NOT EXISTS cannot add a missing column, so upgrade in place.
        columns={row['name'] for row in db.execute('PRAGMA table_info(orders)')}
        if 'notes' not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN notes TEXT NOT NULL DEFAULT ''")
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(7,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=8').fetchone():
        # Wallet and credit records are append-only ledgers.  Balances are
        # calculated from these records instead of being editable numbers.
        # Every new payment capability is disabled by default so an upgrade
        # preserves the original transfer-and-manual-verification workflow.
        db.executescript('''
        CREATE TABLE wallet_ledger (
            id INTEGER PRIMARY KEY,
            staff_id INTEGER NOT NULL REFERENCES staff(id),
            order_id INTEGER REFERENCES orders(id),
            amount_kobo INTEGER NOT NULL CHECK(amount_kobo!=0),
            entry_type TEXT NOT NULL CHECK(entry_type IN ('top_up','order_payment','refund','admin_adjustment')),
            request_key TEXT UNIQUE,
            note TEXT NOT NULL DEFAULT '',
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX idx_wallet_ledger_staff ON wallet_ledger(staff_id,id DESC);
        CREATE INDEX idx_wallet_ledger_order ON wallet_ledger(order_id);
        CREATE TABLE credit_facilities (
            staff_id INTEGER PRIMARY KEY REFERENCES staff(id),
            limit_kobo INTEGER NOT NULL DEFAULT 0 CHECK(limit_kobo>=0),
            active INTEGER NOT NULL DEFAULT 0 CHECK(active IN (0,1)),
            repayment_days INTEGER NOT NULL DEFAULT 7 CHECK(repayment_days BETWEEN 1 AND 365),
            updated_by INTEGER REFERENCES admins(id),
            updated_at TEXT NOT NULL
        );
        CREATE TABLE credit_ledger (
            id INTEGER PRIMARY KEY,
            staff_id INTEGER NOT NULL REFERENCES staff(id),
            order_id INTEGER REFERENCES orders(id),
            amount_kobo INTEGER NOT NULL CHECK(amount_kobo!=0),
            entry_type TEXT NOT NULL CHECK(entry_type IN ('purchase','repayment','refund','admin_adjustment')),
            request_key TEXT UNIQUE,
            note TEXT NOT NULL DEFAULT '',
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX idx_credit_ledger_staff ON credit_ledger(staff_id,id DESC);
        CREATE INDEX idx_credit_ledger_order ON credit_ledger(order_id);
        CREATE TABLE wallet_funding_requests (
            id INTEGER PRIMARY KEY,
            reference TEXT NOT NULL UNIQUE,
            staff_id INTEGER NOT NULL REFERENCES staff(id),
            amount_kobo INTEGER NOT NULL CHECK(amount_kobo>0),
            status TEXT NOT NULL CHECK(status IN ('awaiting_transfer','confirmed','expired','cancelled')),
            request_key TEXT NOT NULL UNIQUE,
            expires_at TEXT NOT NULL,
            expired_at TEXT,
            created_at TEXT NOT NULL,
            confirmed_at TEXT,
            confirmed_by INTEGER REFERENCES admins(id),
            note TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX idx_wallet_funding_requests_staff ON wallet_funding_requests(staff_id,id DESC);
        ''')
        columns={row['name'] for row in db.execute('PRAGMA table_info(orders)')}
        if 'payment_method' not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN payment_method TEXT NOT NULL DEFAULT 'transfer'")
        if 'wallet_paid_kobo' not in columns:
            db.execute('ALTER TABLE orders ADD COLUMN wallet_paid_kobo INTEGER NOT NULL DEFAULT 0')
        if 'credit_paid_kobo' not in columns:
            db.execute('ALTER TABLE orders ADD COLUMN credit_paid_kobo INTEGER NOT NULL DEFAULT 0')
        if 'transfer_due_kobo' not in columns:
            db.execute('ALTER TABLE orders ADD COLUMN transfer_due_kobo INTEGER NOT NULL DEFAULT 0')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(8,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=9').fetchone():
        # Secrets are kept separate from ordinary settings so the admin API can
        # report configuration status without ever returning their values.
        db.execute('CREATE TABLE secure_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated_at TEXT NOT NULL)')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(9,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=10').fetchone():
        # A DVA belongs to a consenting staff member. Contact details are kept
        # in the existing staff record; account identifiers are separate so
        # repeated webhook delivery cannot create duplicate wallet credits.
        columns={row['name'] for row in db.execute('PRAGMA table_info(staff)')}
        if 'payment_email' not in columns:db.execute('ALTER TABLE staff ADD COLUMN payment_email TEXT')
        if 'payment_phone' not in columns:db.execute('ALTER TABLE staff ADD COLUMN payment_phone TEXT')
        if 'payment_consent_at' not in columns:db.execute('ALTER TABLE staff ADD COLUMN payment_consent_at TEXT')
        db.executescript('''
        CREATE TABLE paystack_virtual_accounts (
            staff_id INTEGER PRIMARY KEY REFERENCES staff(id),
            customer_code TEXT,
            account_number TEXT UNIQUE,
            account_name TEXT NOT NULL DEFAULT '',
            bank_name TEXT NOT NULL DEFAULT '',
            provider_slug TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL CHECK(status IN ('pending','active','failed','disabled')),
            error_message TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX idx_paystack_virtual_accounts_number ON paystack_virtual_accounts(account_number);
        ''')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(10,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=11').fetchone():
        columns={row['name'] for row in db.execute('PRAGMA table_info(wallet_funding_requests)')}
        if 'wallet_credit_kobo' not in columns:
            db.execute('ALTER TABLE wallet_funding_requests ADD COLUMN wallet_credit_kobo INTEGER NOT NULL DEFAULT 0')
        if 'fee_kobo' not in columns:
            db.execute('ALTER TABLE wallet_funding_requests ADD COLUMN fee_kobo INTEGER NOT NULL DEFAULT 0')
        db.execute('UPDATE wallet_funding_requests SET wallet_credit_kobo=amount_kobo WHERE wallet_credit_kobo=0')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(11,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=12').fetchone():
        # Checkout attempts are independent of manual transfer records and are
        # retained for reconciliation even when payment is unsuccessful.
        db.executescript('''
        CREATE TABLE payment_attempts (
            id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
            staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE RESTRICT,
            provider TEXT NOT NULL CHECK(provider='paystack'),
            reference TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            amount_kobo INTEGER NOT NULL CHECK(amount_kobo>0),
            currency TEXT NOT NULL DEFAULT 'NGN',
            status TEXT NOT NULL CHECK(status IN ('initialized','pending','paid','failed','cancelled','expired','verification_error')),
            authorization_url TEXT NOT NULL DEFAULT '',
            access_code TEXT NOT NULL DEFAULT '',
            provider_status TEXT NOT NULL DEFAULT '',
            provider_reference TEXT NOT NULL DEFAULT '',
            payment_channel TEXT NOT NULL DEFAULT '',
            error_message TEXT NOT NULL DEFAULT '',
            initialized_at TEXT NOT NULL,
            verified_at TEXT,
            last_checked_at TEXT,
            check_count INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            UNIQUE(order_id,provider)
        );
        CREATE INDEX idx_payment_attempts_status ON payment_attempts(status,last_checked_at);
        CREATE INDEX idx_payment_attempts_order ON payment_attempts(order_id);
        ''')
        columns={row['name'] for row in db.execute('PRAGMA table_info(orders)')}
        if 'payment_source' not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN payment_source TEXT NOT NULL DEFAULT 'manual'")
        if 'payment_reference' not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN payment_reference TEXT NOT NULL DEFAULT ''")
        if 'payment_verified_at' not in columns:
            db.execute('ALTER TABLE orders ADD COLUMN payment_verified_at TEXT')
        if 'payment_error' not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN payment_error TEXT NOT NULL DEFAULT ''")
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(12,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=13').fetchone():
        # Buyer sessions keep a verified staff member signed in across normal
        # page refreshes without ever storing a PIN in browser storage.
        db.execute('CREATE TABLE IF NOT EXISTS buyer_sessions (token_hash TEXT PRIMARY KEY,staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,expires_at TEXT NOT NULL)')
        db.execute('CREATE INDEX IF NOT EXISTS idx_buyer_sessions_expiry ON buyer_sessions(expires_at)')
        from app.security import timestamp
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(13,timestamp()))
    if not db.execute('SELECT 1 FROM schema_migrations WHERE version=14').fetchone():
        # Keep an expiry timestamp separate from the request deadline. This
        # lets the admin view show a clear declined outcome briefly without
        # leaving an ever-growing list of old transfer requests on screen.
        columns={row['name'] for row in db.execute('PRAGMA table_info(wallet_funding_requests)')}
        if 'expired_at' not in columns:
            db.execute('ALTER TABLE wallet_funding_requests ADD COLUMN expired_at TEXT')
        from app.security import timestamp
        now=timestamp()
        db.execute("UPDATE wallet_funding_requests SET expired_at=? WHERE status='expired' AND expired_at IS NULL",(now,))
        db.execute('INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)',(14,now))
    for index,(category,names) in enumerate(SEED.items()):
        db.execute('INSERT OR IGNORE INTO categories(name,sort_order) VALUES (?,?)',(category,index))
        cat_id=db.execute('SELECT id FROM categories WHERE name=?',(category,)).fetchone()['id']
        for order,name in enumerate(names):
            db.execute('INSERT OR IGNORE INTO products(category_id,name,sort_order) VALUES(?,?,?)',(cat_id,name,order))
    default={
        'bank_name':'','account_name':'','account_number':'','payment_instructions':'','app_subtitle':'Order. Pay. Enjoy.',
        # Administrators can use this short, prominent message for time-sensitive
        # customer updates such as flash sales, delivery changes, or promotions.
        'announcement_text':'','announcement_enabled':'0',
        # New payment modules default to off. Turning the master toggle off
        # restores the original manual bank-transfer experience immediately.
        'transfer_checkout_enabled':'1','advanced_payments_enabled':'0','wallet_enabled':'0','wallet_funding_enabled':'0',
        'wallet_checkout_enabled':'0','credit_enabled':'0','credit_checkout_enabled':'0',
        'payment_window_minutes':'30','automatic_transfer_confirmation_enabled':'0',
        'payment_provider':'manual','paystack_preferred_bank':'wema-bank','paystack_mode':'test',
        'wallet_funding_approver_ids':'[]','wallet_refund_approver_ids':'[]'
        ,'paystack_checkout_enabled':'0'
    }
    for k,v in default.items():db.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)',(k,v))
    db.close()

def audit(db,actor,action,entity,entity_id,details=''):
    from app.security import timestamp
    db.execute('INSERT INTO audit(actor,action,entity,entity_id,details,created_at) VALUES(?,?,?,?,?,?)',(actor,action,entity,str(entity_id),details[:1000],timestamp()))

def get_open_session(db):
    from app.security import timestamp
    return db.execute("SELECT * FROM order_sessions WHERE status='open' AND (closes_at IS NULL OR closes_at>?) ORDER BY id DESC LIMIT 1",(timestamp(),)).fetchone()

def current_session(db):
    return db.execute('SELECT * FROM order_sessions ORDER BY id DESC LIMIT 1').fetchone()

def lagos_date():return datetime.now(ZoneInfo('Africa/Lagos')).date().isoformat()
