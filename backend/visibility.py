"""Business-wide stock audience; enforced before disclosure and new requests."""
from .store import Error


def allowed(db, owner, viewer):
    if owner == viewer:
        return True
    row = db.execute('SELECT stock_visibility FROM users WHERE id=?', (owner,)).fetchone()
    return bool(row and (row['stock_visibility'] == 'all' or (
        row['stock_visibility'] == 'selected' and db.execute(
            'SELECT 1 FROM stock_audience WHERE owner_id=? AND viewer_id=?', (owner, viewer)).fetchone())))


def audience(store, user):
    with store.connect() as db:
        mode = db.execute('SELECT stock_visibility FROM users WHERE id=?', (user['id'],)).fetchone()[0]
        selected = [r[0] for r in db.execute('SELECT viewer_id FROM stock_audience WHERE owner_id=?', (user['id'],))]
        businesses = [dict(r) for r in db.execute("SELECT id,name,COALESCE(NULLIF(business_type,''),role) AS role,lat,lon FROM users WHERE id!=? ORDER BY name", (user['id'],))]
        for b in businesses:
            b['can_view'] = allowed(db, user['id'], b['id'])
    return dict(mode=mode, selected=selected, businesses=businesses)


def update(store, user, data):
    mode=data.get('mode')
    ids=data.get('selected', [])
    if mode not in ('all','selected','private') or not isinstance(ids,list) or len(ids)>10000 or any(type(i) is not int for i in ids):
        raise Error('Invalid stock audience.')
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        known={r[0] for r in db.execute('SELECT id FROM users WHERE id!=?', (user['id'],))}
        if not set(ids)<=known:raise Error('Choose existing businesses only.')
        db.execute('UPDATE users SET stock_visibility=? WHERE id=?',(mode,user['id']))
        db.execute('DELETE FROM stock_audience WHERE owner_id=?',(user['id'],))
        db.executemany('INSERT INTO stock_audience VALUES(?,?)',[(user['id'],i) for i in set(ids)])
    return audience(store,user)
