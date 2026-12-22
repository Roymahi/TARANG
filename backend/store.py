"""SQLite persistence, account isolation and validation for TARANG."""
from contextlib import contextmanager
import hashlib
import hmac
import math
import re
import secrets
import sqlite3
import time
from pathlib import Path
from .planner import distance_km, plan_recovery


class Error(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def text(value, label, limit=100):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise Error(f'{label} is required and must be at most {limit} characters.')
    return value.strip()


def num(value, label, minimum=0, maximum=10000000, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value) or not minimum <= value <= maximum:
        raise Error(f'{label} must be between {minimum} and {maximum}.')
    if integer and value != int(value):
        raise Error(f'{label} must be a whole number.')
    return int(value) if integer else float(value)


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),260000).hex()


class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.executescript('''
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('retailer','supplier')),
                    name TEXT NOT NULL, address TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL,
                    delivery_fee REAL NOT NULL DEFAULT 0, delivery_per_km REAL NOT NULL DEFAULT 0,
                    demo INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS goods (
                    id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
                    unit TEXT NOT NULL, mass_kg REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS inventory (
                    user_id INTEGER NOT NULL REFERENCES users(id), good_id INTEGER NOT NULL REFERENCES goods(id),
                    quantity INTEGER NOT NULL CHECK(quantity>=0), unit_price REAL NOT NULL CHECK(unit_price>0),
                    daily_demand REAL NOT NULL DEFAULT 0, lead_days INTEGER NOT NULL DEFAULT 1,
                    updated_at INTEGER NOT NULL, PRIMARY KEY(user_id,good_id));
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), expires INTEGER NOT NULL);
            ''')
            if 'business_type' not in {r['name'] for r in db.execute('PRAGMA table_info(users)')}:
                db.execute("ALTER TABLE users ADD COLUMN business_type TEXT NOT NULL DEFAULT ''")
            if 'stock_visibility' not in {r['name'] for r in db.execute('PRAGMA table_info(users)')}:
                db.execute("ALTER TABLE users ADD COLUMN stock_visibility TEXT NOT NULL DEFAULT 'all'")
            db.execute('CREATE TABLE IF NOT EXISTS stock_audience (owner_id INTEGER NOT NULL REFERENCES users(id),viewer_id INTEGER NOT NULL REFERENCES users(id),PRIMARY KEY(owner_id,viewer_id))')
            if 'phone' not in {r['name'] for r in db.execute('PRAGMA table_info(users)')}:
                db.execute("ALTER TABLE users ADD COLUMN phone TEXT NOT NULL DEFAULT ''")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY, sender_id INTEGER NOT NULL REFERENCES users(id),
                    recipient_id INTEGER NOT NULL REFERENCES users(id), body TEXT NOT NULL,
                    created_at INTEGER NOT NULL, CHECK(sender_id != recipient_id));
                CREATE INDEX IF NOT EXISTS messages_pair ON messages(sender_id,recipient_id,id);
                CREATE TABLE IF NOT EXISTS chat_reads (
                    user_id INTEGER NOT NULL REFERENCES users(id), peer_id INTEGER NOT NULL REFERENCES users(id),
                    last_id INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id,peer_id));
                CREATE TABLE IF NOT EXISTS stock_requests (
                    id INTEGER PRIMARY KEY, sender_id INTEGER NOT NULL REFERENCES users(id),
                    recipient_id INTEGER NOT NULL REFERENCES users(id), good_id INTEGER NOT NULL REFERENCES goods(id),
                    quantity INTEGER NOT NULL CHECK(quantity>0), unit_price REAL NOT NULL, note TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','declined','cancelled','fulfilled')),
                    created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, request_key TEXT NOT NULL,
                    UNIQUE(sender_id,request_key), CHECK(sender_id != recipient_id));
                CREATE TABLE IF NOT EXISTS request_events (
                    id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES stock_requests(id),
                    actor_id INTEGER NOT NULL REFERENCES users(id), status TEXT NOT NULL, created_at INTEGER NOT NULL);
            """)
            for sku,name,unit,mass in [('BEARING-B7','Bearing B7','piece',.25),('RICE-25KG','Rice — 25 kg bag','bag',25),
                                       ('OIL-1L','Cooking oil — 1 litre','bottle',1),('SUGAR-1KG','Sugar — 1 kg pack','pack',1),
                                       ('BOX-M','Packing box — medium','box',.15)]:
                db.execute('INSERT OR IGNORE INTO goods(sku,name,unit,mass_kg) VALUES(?,?,?,?)',(sku,name,unit,mass))

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def public_user(row):
        return {**{k:row[k] for k in ['id','email','name','address','lat','lon','delivery_fee','delivery_per_km','demo','phone']},'role':row['business_type'] or row['role']}

    def register(self, data, demo=False):
        email=text(data.get('email'),'Email',254).lower()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):
            raise Error('Enter a valid email address.')
        password=data.get('password')
        if not isinstance(password,str) or not 10<=len(password)<=128:
            raise Error('Use a password with 10–128 characters.')
        role=data.get('role')
        if role not in ('retailer','supplier','producer','warehouse','transporter','buyer'):
            raise Error('Choose a valid business role.')
        phone=self.validate_phone(data.get('phone',''))
        profile=self.validate_profile(data)
        salt=secrets.token_hex(16)
        hashed=password_hash(password,salt)
        try:
            with self.connect() as db:
                cursor=db.execute('INSERT INTO users(email,password_hash,salt,role,name,address,lat,lon,delivery_fee,delivery_per_km,demo) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                    (email,hashed,salt,'retailer' if role in ('retailer','buyer') else 'supplier',*profile,int(demo)))
                db.execute('UPDATE users SET phone=?,business_type=? WHERE id=?',(phone,role,cursor.lastrowid))
                return self.public_user(db.execute('SELECT * FROM users WHERE id=?',(cursor.lastrowid,)).fetchone())
        except sqlite3.IntegrityError:
            raise Error('An account with that email already exists.',409)

    @staticmethod
    def validate_phone(value):
        if not isinstance(value,str) or (value.strip() and not re.fullmatch(r'[+0-9() -]{7,25}',value.strip())):
            raise Error('Enter a valid phone number (7–25 characters), or leave it blank.')
        return value.strip()

    @staticmethod
    def validate_profile(data):
        return (text(data.get('name'),'Business name'),text(data.get('address'),'Area / address',200),
                num(data.get('lat'),'Latitude',-85,85),num(data.get('lon'),'Longitude',-180,180),
                num(data.get('delivery_fee',0),'Delivery fee',0,100000),
                num(data.get('delivery_per_km',0),'Delivery rate per km',0,10000))

    def login(self, email, password):
        if not isinstance(email,str) or not isinstance(password,str) or len(password)>128:
            raise Error('Incorrect email or password.',401)
        with self.connect() as db:
            row=db.execute('SELECT * FROM users WHERE email=?',(email.strip().lower(),)).fetchone()
            hashed=password_hash(password,row['salt'] if row else '00'*16)
            if not row or not hmac.compare_digest(hashed,row['password_hash']):
                raise Error('Incorrect email or password.',401)
            token=secrets.token_urlsafe(32)
            db.execute('DELETE FROM sessions WHERE expires<?',(int(time.time()),))
            db.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),row['id'],int(time.time())+86400))
            return self.public_user(row),token

    def authenticate(self, token):
        with self.connect() as db:
            row=db.execute('SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token_hash=? AND s.expires>?',
                (hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
            if not row:
                raise Error('Please sign in to continue.',401)
            return self.public_user(row)

    def logout(self, token):
        with self.connect() as db:
            db.execute('DELETE FROM sessions WHERE token_hash=?',(hashlib.sha256(token.encode()).hexdigest(),))

    def profile(self, user_id, data):
        values=self.validate_profile(data)
        phone=self.validate_phone(data.get('phone',''))
        with self.connect() as db:
            if 'phone' in data:
                db.execute('UPDATE users SET phone=? WHERE id=?',(phone,user_id))
            db.execute('UPDATE users SET name=?,address=?,lat=?,lon=?,delivery_fee=?,delivery_per_km=? WHERE id=?',(*values,user_id))
            return self.public_user(db.execute('SELECT * FROM users WHERE id=?',(user_id,)).fetchone())

    def goods(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute('SELECT * FROM goods ORDER BY name')]

    def add_good(self, data):
        sku=text(data.get('sku'),'SKU',40).upper()
        if not re.fullmatch(r'[A-Z0-9_-]+',sku):
            raise Error('SKU must contain letters, numbers, hyphens or underscores.')
        values=(sku,text(data.get('name'),'Good name'),text(data.get('unit'),'Unit',30),num(data.get('mass_kg'),'Weight per unit (kg)',.001,10000))
        try:
            with self.connect() as db:
                cur=db.execute('INSERT INTO goods(sku,name,unit,mass_kg) VALUES(?,?,?,?)',values)
                return dict(db.execute('SELECT * FROM goods WHERE id=?',(cur.lastrowid,)).fetchone())
        except sqlite3.IntegrityError:
            raise Error('That SKU already exists. Select it from the goods list.',409)

    def inventory(self, user_id):
        with self.connect() as db:
            return [dict(r) for r in db.execute('SELECT i.*,g.name,g.sku,g.unit,g.mass_kg FROM inventory i JOIN goods g ON g.id=i.good_id WHERE i.user_id=? ORDER BY g.name',(user_id,))]

    def save_inventory(self, user, data):
        gid=num(data.get('good_id'),'Good',1,100000000,True)
        quantity=num(data.get('quantity'),'Quantity',0,10000000,True)
        price=num(data.get('unit_price'),'Price',.01,10000000)
        demand=num(data.get('daily_demand',0),'Daily sales',0,1000000)
        lead=num(data.get('lead_days',1),'Delivery time',1,60,True)
        with self.connect() as db:
            if not db.execute('SELECT id FROM goods WHERE id=?',(gid,)).fetchone():
                raise Error('Choose a good from the catalogue.')
            db.execute('''INSERT INTO inventory VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id,good_id)
                DO UPDATE SET quantity=excluded.quantity,unit_price=excluded.unit_price,daily_demand=excluded.daily_demand,
                lead_days=excluded.lead_days,updated_at=excluded.updated_at''',
                (user['id'],gid,quantity,price,demand if user['role'] in ('retailer','buyer') else 0,lead if user['role'] in ('supplier','producer','warehouse') else 1,int(time.time())))
        return self.inventory(user['id'])

    def delete_inventory(self, user_id, gid):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute("SELECT 1 FROM stock_requests WHERE recipient_id=? AND good_id=? AND status='accepted'",(user_id,gid)).fetchone():
                raise Error('Finish or cancel accepted requests for this good before removing its listing.',409)
            db.execute('DELETE FROM inventory WHERE user_id=? AND good_id=?',(user_id,gid))

    def suppliers(self, user, gid, radius):
        with self.connect() as db:
            rows=db.execute('''SELECT u.id AS supplier_id,u.name,u.address,u.lat,u.lon,u.delivery_fee,u.delivery_per_km,u.demo,
                i.quantity,i.unit_price,i.lead_days,i.updated_at,g.id AS good_id,g.name AS good_name,g.unit,g.sku
                FROM users u JOIN inventory i ON i.user_id=u.id JOIN goods g ON g.id=i.good_id
                WHERE COALESCE(NULLIF(u.business_type,''),u.role) IN ('supplier','producer','warehouse') AND i.good_id=? AND i.quantity>0 AND u.id!=?''',(gid,user['id']))
            suppliers=[]
            for row in rows:
                from .visibility import allowed
                if not allowed(db,row['supplier_id'],user['id']):continue
                s=dict(row)
                s['distance_km']=distance_km(user['lat'],user['lon'],s['lat'],s['lon'])
                if s['distance_km']<=radius:
                    suppliers.append(s)
            return sorted(suppliers,key=lambda s:(s['distance_km'],s['supplier_id']))

    def plan(self, user, data):
        if user['role'] not in ('retailer','buyer'):
            raise Error('Only retailers can run stock checks.',403)
        gid=num(data.get('good_id'),'Good',1,100000000,True)
        duration=num(data.get('duration'),'Delay',1,30,True)
        percent=num(data.get('demand_percent',0),'Demand increase',0,200)
        radius=num(data.get('radius_km',100),'Search radius',1,2000)
        objective=data.get('objective','balanced')
        if objective not in ('balanced','cost','sales','carbon'):
            raise Error('Choose a supported planning preference.')
        item=next((i for i in self.inventory(user['id']) if i['good_id']==gid),None)
        if not item:
            raise Error('Add this good to your stock first.',404)
        if item['daily_demand']<=0:
            raise Error('Set daily sales above zero for this good before running a check.')
        suppliers=self.suppliers(user,gid,radius)
        excluded=data.get('unavailable_supplier_ids',[])
        if not isinstance(excluded,list) or len(excluded)>100 or any(type(i)!=int for i in excluded):
            raise Error('Invalid unavailable suppliers.')
        selected=[s for s in suppliers if s['supplier_id'] not in excluded]
        result=plan_recovery(item,selected,duration,percent,objective)
        return {**result,'good':item,'suppliers':suppliers,'unavailable_supplier_ids':excluded,
                'radius_km':radius,'generated_at':int(time.time()),
                'assumptions':['No regular replenishment during the delay; selected recovery deliveries arrive before sales.',
                  'Supplier stock is shared availability, not a reservation. Another retailer may buy it.',
                  'Distances are straight-line estimates; delivery times are entered by suppliers, not calculated road times.',
                  'Cost is total extra goods procurement plus listed delivery charges, not profit or marginal emergency premium.',
                  'Freight emissions estimate: 0.18 kg CO2e per tonne-km using listed product mass and straight-line distance. Not a route or whole-trip footprint.',
                  'Candidates are individual suppliers and three greedy combinations, not a globally optimal allocation.']}

    def relocate_legacy_demo(self):
        """Move only untouched Pune-area demo locations; keep stock and real accounts intact."""
        moves = [
            ('retailer@tarang.demo', 'Pune Hardware', 'Kopargaon Hardware', 18.5314, 73.8446, 19.885, 74.4762),
            ('grocer@tarang.demo', 'Asha Grocery', 'Asha Grocery', 18.5074, 73.8077, 19.879, 74.480),
            ('supplier@tarang.demo', 'Pune Wholesale', 'Kopargaon Wholesale', 18.4849, 73.8725, 19.891, 74.485),
            ('chakan@tarang.demo', 'Chakan Supply Co.', 'Kopargaon Supply Co.', 18.7606, 73.8635, 19.912, 74.501),
        ]
        with self.connect() as db:
            for email, old_name, name, old_lat, old_lon, lat, lon in moves:
                db.execute("""UPDATE users SET name=CASE WHEN name=? THEN ? ELSE name END,
                    address='Kopargaon (sample location)',lat=?,lon=?
                    WHERE email=? AND demo=1 AND lat=? AND lon=?""",
                    (old_name,name,lat,lon,email,old_lat,old_lon))

    def seed_demo(self):
        self.relocate_legacy_demo()
        businesses=[('retailer@tarang.demo','retailer','Kopargaon Hardware','Kopargaon (sample location)',19.885,74.4762,0,0),
                    ('grocer@tarang.demo','retailer','Asha Grocery','Kopargaon (sample location)',19.879,74.480,0,0),
                    ('market@tarang.demo','retailer','Nashik Essentials','Nashik',19.9975,73.7898,0,0),
                    ('supplier@tarang.demo','supplier','Kopargaon Wholesale','Kopargaon (sample location)',19.891,74.485,150,8),
                    ('chakan@tarang.demo','supplier','Kopargaon Supply Co.','Kopargaon outskirts (sample location)',19.912,74.501,250,6),
                    ('nashik@tarang.demo','supplier','Nashik Distributors','Nashik',19.9975,73.7898,300,5),
                    ('mumbai@tarang.demo','supplier','Mumbai Trade House','Mumbai',19.0760,72.8777,350,7)]
        stock=[[(1,420,810,84),(5,120,35,20)],[(2,12,1450,4),(3,30,160,10),(4,25,55,8)],
               [(2,20,1500,5),(3,40,165,12)],[(1,180,42,1),(2,40,1200,1),(3,120,125,1),(4,200,38,1)],
               [(1,300,38,2),(5,500,18,2),(3,80,120,2)],[(1,600,35,3),(2,80,1150,2),(4,300,36,2)],
               [(1,1000,32,4),(2,160,1100,3),(3,300,115,3),(5,1500,15,3)]]
        # Seed only missing accounts, never overwrite existing shared stock.
        for record,items in zip(businesses,stock):
            email,role,name,address,lat,lon,fee,rate=record
            with self.connect() as db:
                if db.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone():
                    continue
            user=self.register(dict(email=email,password='TarangDemo123!',role=role,name=name,address=address,lat=lat,lon=lon,delivery_fee=fee,delivery_per_km=rate),demo=True)
            for gid,quantity,price,extra in items:
                self.save_inventory(user,dict(good_id=gid,quantity=quantity,unit_price=price,
                    daily_demand=extra if role=='retailer' else 0,lead_days=extra if role=='supplier' else 1))
