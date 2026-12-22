"""Authenticated business directory, participant-only chat and atomic stock requests."""
import re
import time
from .store import Error, num, text
from .planner import distance_km
from .visibility import allowed

KOPARGAON=(19.885,74.4762)
PUBLIC_FIELDS=['id','name','role','address','lat','lon','email','phone','delivery_fee','delivery_per_km','demo']


def business(store, user_id, viewer=None):
    with store.connect() as db:
        row=db.execute('SELECT * FROM users WHERE id=?',(user_id,)).fetchone()
        if not row:raise Error('Business not found.',404)
        result={key:row[key] for key in PUBLIC_FIELDS}
        result['role']=row['business_type'] or row['role']
        result['stock']=[dict(r) for r in db.execute('''SELECT i.good_id,i.quantity,i.unit_price,i.lead_days,i.updated_at,
            g.name,g.sku,g.unit,g.mass_kg FROM inventory i JOIN goods g ON g.id=i.good_id WHERE i.user_id=? ORDER BY g.name''',(user_id,))]
        result['stock_hidden']=viewer is not None and not allowed(db,user_id,viewer['id'])
        if result['stock_hidden']:result['stock']=[]
        return result


def directory(store,user,query):
    try:
        radius=num(float(query.get('radius_km',['100'])[0]),'Radius',1,2000)
        gid=num(int(query.get('good_id',['0'])[0]),'Good',0,100000000,True)
    except (ValueError,IndexError):raise Error('Invalid directory filter.')
    role=query.get('role',['all'])[0]
    if role not in ('all','retailer','supplier','producer','warehouse','transporter','buyer'):raise Error('Invalid business type.')
    center=query.get('center',['kopargaon'])[0]
    if center not in ('kopargaon','me'):raise Error('Invalid search centre.')
    lat,lon=KOPARGAON if center=='kopargaon' else (user['lat'],user['lon'])
    with store.connect() as db:
        users=[dict(r) for r in db.execute('SELECT * FROM users ORDER BY name')]
        visible={r['id'] for r in users if allowed(db,r['id'],user['id'])}
        stock=[dict(r) for r in db.execute('''SELECT i.user_id,i.good_id,i.quantity,i.unit_price,i.lead_days,i.updated_at,
            g.name,g.sku,g.unit,g.mass_kg FROM inventory i JOIN goods g ON g.id=i.good_id ORDER BY g.name''')]
    grouped={}
    for item in stock:
        owner=item.pop('user_id')
        if owner in visible:grouped.setdefault(owner,[]).append(item)
    results=[]
    for row in users:
        row['role']=row['business_type'] or row['role']
        if role!='all' and row['role']!=role:continue
        distance=distance_km(lat,lon,row['lat'],row['lon'])
        items=grouped.get(row['id'],[])
        if distance>radius or (gid and not any(i['good_id']==gid for i in items)):continue
        results.append({**{k:row[k] for k in PUBLIC_FIELDS},'distance_km':distance,'stock':items,'stock_hidden':row['id'] not in visible})
    return {'businesses':sorted(results,key=lambda b:(b['distance_km'],b['id'])),
            'center':{'lat':lat,'lon':lon,'label':'Kopargaon' if center=='kopargaon' else user['name']},'updated_at':int(time.time())}


def peer_check(db,user_id,peer):
    peer=num(peer,'Business',1,100000000,True)
    if peer==user_id:raise Error('Choose another business.')
    if not db.execute('SELECT 1 FROM users WHERE id=?',(peer,)).fetchone():raise Error('Business not found.',404)
    return peer


def send_message(store,user,data):
    body=text(data.get('body'),'Message',2000)
    with store.connect() as db:
        peer=peer_check(db,user['id'],data.get('peer_id'))
        cur=db.execute('INSERT INTO messages(sender_id,recipient_id,body,created_at) VALUES(?,?,?,?)',
                       (user['id'],peer,body,int(time.time())))
        return {'message':dict(db.execute('SELECT * FROM messages WHERE id=?',(cur.lastrowid,)).fetchone())}


def messages(store,user,peer,after=0):
    after=num(after,'Message cursor',0,1000000000,True)
    with store.connect() as db:
        peer=peer_check(db,user['id'],peer)
        rows=[dict(r) for r in db.execute('''SELECT * FROM messages WHERE id>? AND
            ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?)) ORDER BY id LIMIT 101''',
            (after,user['id'],peer,peer,user['id']))]
    return {'messages':rows[:100],'has_more':len(rows)>100,'peer':business(store,peer,user)}


def mark_read(store,user,data):
    last=num(data.get('last_id'),'Message cursor',0,1000000000,True)
    with store.connect() as db:
        peer=peer_check(db,user['id'],data.get('peer_id'))
        # Clamp to an actual received message; clients cannot mark unseen future messages read.
        row=db.execute('SELECT MAX(id) AS id FROM messages WHERE sender_id=? AND recipient_id=? AND id<=?',
                       (peer,user['id'],last)).fetchone()
        if row['id']:
            db.execute('''INSERT INTO chat_reads VALUES(?,?,?) ON CONFLICT(user_id,peer_id)
                DO UPDATE SET last_id=MAX(last_id,excluded.last_id)''',(user['id'],peer,row['id']))
    return {'ok':True}


def threads(store,user):
    with store.connect() as db:
        rows=db.execute('''SELECT CASE WHEN sender_id=? THEN recipient_id ELSE sender_id END AS peer_id, MAX(id) AS latest
            FROM messages WHERE sender_id=? OR recipient_id=? GROUP BY peer_id''',(user['id'],user['id'],user['id'])).fetchall()
        result=[]
        for row in rows:
            peer=db.execute("SELECT id,name,COALESCE(NULLIF(business_type,''),role) AS role FROM users WHERE id=?",(row['peer_id'],)).fetchone()
            last=db.execute('SELECT * FROM messages WHERE id=?',(row['latest'],)).fetchone()
            unread=db.execute('''SELECT COUNT(*) AS n FROM messages WHERE sender_id=? AND recipient_id=?
                AND id>COALESCE((SELECT last_id FROM chat_reads WHERE user_id=? AND peer_id=?),0)''',
                (peer['id'],user['id'],user['id'],peer['id'])).fetchone()['n']
            result.append({'peer':dict(peer),'last_message':dict(last),'unread':unread})
    return {'threads':sorted(result,key=lambda t:t['last_message']['id'],reverse=True)}


def create_request(store,user,data):
    gid=num(data.get('good_id'),'Good',1,100000000,True)
    quantity=num(data.get('quantity'),'Quantity',1,10000000,True)
    note=data.get('note','')
    if not isinstance(note,str) or len(note)>1000:raise Error('Request note must be at most 1,000 characters.')
    key=text(data.get('request_key'),'Request identifier',80)
    if not re.fullmatch(r'[A-Za-z0-9_-]{12,80}',key):raise Error('Invalid request identifier.')
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        peer=peer_check(db,user['id'],data.get('recipient_id'))
        existing=db.execute('SELECT * FROM stock_requests WHERE sender_id=? AND request_key=?',(user['id'],key)).fetchone()
        if existing:
            if (existing['recipient_id'],existing['good_id'],existing['quantity'],existing['note'])!=(peer,gid,quantity,note.strip()):
                raise Error('This request identifier was already used for different details.',409)
            return {'request':dict(existing)}
        if not allowed(db,peer,user['id']):raise Error('This business has restricted stock access.',403)
        item=db.execute('SELECT * FROM inventory WHERE user_id=? AND good_id=?',(peer,gid)).fetchone()
        if not item or item['quantity']<quantity:raise Error('Not enough available stock. Refresh this business before requesting.',409)
        now=int(time.time())
        cur=db.execute('''INSERT INTO stock_requests(sender_id,recipient_id,good_id,quantity,unit_price,note,created_at,updated_at,request_key)
            VALUES(?,?,?,?,?,?,?,?,?)''',(user['id'],peer,gid,quantity,item['unit_price'],note.strip(),now,now,key))
        db.execute('INSERT INTO request_events(request_id,actor_id,status,created_at) VALUES(?,?,?,?)',(cur.lastrowid,user['id'],'pending',now))
        return {'request':dict(db.execute('SELECT * FROM stock_requests WHERE id=?',(cur.lastrowid,)).fetchone())}


def requests(store,user):
    with store.connect() as db:
        rows=[dict(r) for r in db.execute('''SELECT r.*,g.name AS good_name,g.unit,g.sku,
            s.name AS sender_name,t.name AS recipient_name FROM stock_requests r
            JOIN goods g ON g.id=r.good_id JOIN users s ON s.id=r.sender_id JOIN users t ON t.id=r.recipient_id
            WHERE r.sender_id=? OR r.recipient_id=? ORDER BY r.updated_at DESC,r.id DESC''',(user['id'],user['id']))]
        for row in rows:
            row['events']=[dict(r) for r in db.execute('SELECT actor_id,status,created_at FROM request_events WHERE request_id=? ORDER BY id',(row['id'],))]
    return {'requests':rows}


def transition(store,user,data):
    rid=num(data.get('request_id'),'Request',1,100000000,True)
    action=data.get('action')
    if action not in ('accept','decline','cancel','receive'):raise Error('Unknown request action.')
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        r=db.execute('SELECT * FROM stock_requests WHERE id=?',(rid,)).fetchone()
        if not r or user['id'] not in (r['sender_id'],r['recipient_id']):raise Error('Request not found.',404)
        status=r['status'];new={'accept':'accepted','decline':'declined','cancel':'cancelled','receive':'fulfilled'}[action]
        if action in ('accept','decline') and user['id']!=r['recipient_id']:raise Error('Only the receiving business can respond.',403)
        if action=='receive' and user['id']!=r['sender_id']:raise Error('Only the requester can confirm receipt.',403)
        if action=='cancel' and status=='pending' and user['id']!=r['sender_id']:raise Error('Decline incoming requests instead.',403)
        if status==new:return {'ok':True,'status':new}  # retries never adjust stock twice
        if (action in ('accept','decline') and status!='pending') or (action=='receive' and status!='accepted') or (action=='cancel' and status not in ('pending','accepted')):
            raise Error('This request has already changed. Refresh to see its current status.',409)
        now=int(time.time())
        if action=='accept':
            changed=db.execute('UPDATE inventory SET quantity=quantity-?,updated_at=? WHERE user_id=? AND good_id=? AND quantity>=?',
                               (r['quantity'],now,r['recipient_id'],r['good_id'],r['quantity'])).rowcount
            if not changed:raise Error('Not enough stock remains to accept this request.',409)
        elif action=='cancel' and status=='accepted':
            db.execute('UPDATE inventory SET quantity=quantity+?,updated_at=? WHERE user_id=? AND good_id=?',
                       (r['quantity'],now,r['recipient_id'],r['good_id']))
        elif action=='receive':
            db.execute('''INSERT INTO inventory(user_id,good_id,quantity,unit_price,daily_demand,lead_days,updated_at)
                VALUES(?,?,?,?,0,1,?) ON CONFLICT(user_id,good_id) DO UPDATE SET
                quantity=quantity+excluded.quantity,updated_at=excluded.updated_at''',
                (r['sender_id'],r['good_id'],r['quantity'],r['unit_price'],now))
        db.execute('UPDATE stock_requests SET status=?,updated_at=? WHERE id=?',(new,now,rid))
        db.execute('INSERT INTO request_events(request_id,actor_id,status,created_at) VALUES(?,?,?,?)',(rid,user['id'],new,now))
        return {'ok':True,'status':new}
