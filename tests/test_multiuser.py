import hashlib
import io
import json
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from pathlib import Path
from backend.store import Store, Error
from backend.planner import distance_km, simulate, plan_recovery
from server import App, make_handler


def account(email,role='retailer',**kw):
    return dict(email=email,password='A-strong-test-password',role=role,name=email.split('@')[0],
                address='Pune',lat=18.52,lon=73.85,**kw)


class BusinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=App(Path(self.tmp.name)/'test.db')
        self.store=self.app.store
        self.a=self.store.register(account('a@example.com'))
        self.b=self.store.register(account('b@example.com'))
        self.s=self.store.register(account('s@example.com','supplier'))
        self.token=self.store.login('a@example.com','A-strong-test-password')[1]
        self.store.save_inventory(self.a,dict(good_id=1,quantity=100,unit_price=100,daily_demand=30))
        self.store.save_inventory(self.b,dict(good_id=1,quantity=900,unit_price=200,daily_demand=20))
        self.store.save_inventory(self.s,dict(good_id=1,quantity=50,unit_price=10,lead_days=2))

    def tearDown(self):self.tmp.cleanup()

    def test_passwords_and_sessions_not_stored_plaintext(self):
        with self.store.connect() as db:
            user=db.execute('SELECT * FROM users WHERE id=?',(self.a['id'],)).fetchone()
            self.assertNotIn('A-strong',user['password_hash'])
            session=db.execute('SELECT * FROM sessions').fetchone()
            self.assertEqual(session['token_hash'],hashlib.sha256(self.token.encode()).hexdigest())
        self.assertNotIn('password_hash',self.store.authenticate(self.token))

    def test_invalid_and_expired_sessions(self):
        with self.assertRaises(Error):self.store.authenticate('wrong')
        with self.store.connect() as db:db.execute('UPDATE sessions SET expires=?',(int(time.time())-1,))
        with self.assertRaises(Error):self.store.authenticate(self.token)

    def test_logout_revokes_session(self):
        self.store.logout(self.token)
        with self.assertRaises(Error):self.store.authenticate(self.token)

    def test_inventory_cannot_be_read_or_written_as_other_user(self):
        value,_=self.app.dispatch('GET','/api/inventory',{},self.token,{'user_id':[str(self.b['id'])]})
        self.assertEqual(value['inventory'][0]['quantity'],100)
        self.app.dispatch('PUT','/api/inventory',dict(user_id=self.b['id'],good_id=1,quantity=5,unit_price=100,daily_demand=30),self.token)
        self.assertEqual(self.store.inventory(self.b['id'])[0]['quantity'],900)
        self.assertEqual(self.store.inventory(self.a['id'])[0]['quantity'],5)
        self.app.dispatch('DELETE','/api/inventory',dict(user_id=self.b['id'],good_id=1),self.token)
        self.assertEqual(len(self.store.inventory(self.b['id'])),1)

    def test_other_retailers_never_appear_as_suppliers(self):
        rows=self.store.suppliers(self.a,1,100)
        self.assertEqual([r['supplier_id'] for r in rows],[self.s['id']])
        for forbidden in ['email','password_hash','daily_demand']:
            self.assertNotIn(forbidden,rows[0])

    def test_supplier_cannot_run_retailer_checks(self):
        with self.assertRaises(Error) as ctx:self.store.plan(self.s,dict(good_id=1,duration=10))
        self.assertEqual(ctx.exception.status,403)

    def test_plan_uses_own_stock_and_respects_supplier_availability(self):
        r=self.store.plan(self.a,dict(good_id=1,duration=10))
        self.assertEqual(r['baseline']['missing'],200)
        self.assertEqual(r['good']['quantity'],100)
        for p in r['plans']:
            self.assertTrue(all(s['quantity']<=50 for s in p['shipments']))
        self.assertEqual(self.store.inventory(self.s['id'])[0]['quantity'],50,'Preview must not consume shared stock')

    def test_supplier_changes_are_shared_and_persistent(self):
        self.store.save_inventory(self.s,dict(good_id=1,quantity=10,unit_price=15,lead_days=3))
        other=Store(self.store.path)
        rows=other.suppliers(self.a,1,100)
        self.assertEqual((rows[0]['quantity'],rows[0]['unit_price'],rows[0]['lead_days']),(10,15,3))
        self.assertEqual(other.suppliers(self.b,1,100)[0]['quantity'],10)

    def test_filters_good_out_of_stock_radius_and_unavailable(self):
        self.assertEqual(self.store.suppliers(self.a,2,100),[])
        r=self.store.plan(self.a,dict(good_id=1,duration=10,unavailable_supplier_ids=[self.s['id']]))
        self.assertEqual(len(r['plans']),1)
        self.store.profile(self.s['id'],dict(name='Far supplier',address='Far away',lat=0,lon=0))
        self.assertEqual(self.store.suppliers(self.a,1,25),[])
        self.store.profile(self.s['id'],dict(name='Near supplier',address='Pune',lat=18.52,lon=73.85))
        self.store.save_inventory(self.s,dict(good_id=1,quantity=0,unit_price=10,lead_days=1))
        self.assertEqual(self.store.suppliers(self.a,1,100),[])

    def test_validation(self):
        for bad in [-1,float('nan'),float('inf'),1.5,True]:
            with self.assertRaises(Error):self.store.save_inventory(self.a,dict(good_id=1,quantity=bad,unit_price=10))
        for body in [dict(good_id=1,duration=0),dict(good_id=1,duration=31),dict(good_id=2,duration=10),
                     dict(good_id=1,duration=10,objective='fake'),dict(good_id=1,duration=10,radius_km=float('nan'))]:
            with self.assertRaises(Error):self.store.plan(self.a,body)
        with self.assertRaises(Error):self.store.register(account('a@example.com'))
        with self.assertRaises(Error):self.store.login('a@example.com','wrong password')

    def test_parallel_updates_remain_in_separate_accounts(self):
        def update(user,value):
            self.store.save_inventory(user,dict(good_id=1,quantity=value,unit_price=12,daily_demand=3))
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda pair:update(*pair),[(self.a,71),(self.b,99)]))
        self.assertEqual(self.store.inventory(self.a['id'])[0]['quantity'],71)
        self.assertEqual(self.store.inventory(self.b['id'])[0]['quantity'],99)

    def test_catalogue_matching_by_sku(self):
        g=self.store.add_good(dict(sku='TEST-BOX',name='Special box',unit='box',mass_kg=.2))
        self.store.save_inventory(self.s,dict(good_id=g['id'],quantity=12,unit_price=8))
        self.assertEqual(self.store.suppliers(self.a,g['id'],100)[0]['quantity'],12)
        with self.assertRaises(Error):self.store.add_good(dict(sku='test-box',name='Other box',unit='box',mass_kg=.3))


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.item=dict(quantity=100,daily_demand=30,unit_price=100,mass_kg=1)
        self.suppliers=[dict(supplier_id=i,name=f'Supplier {i}',quantity=100,lead_days=day,unit_price=10,
                            distance_km=distance,delivery_fee=100,delivery_per_km=2) for i,day,distance in [(1,2,10),(2,3,20)]]

    def test_distance_known_and_identical_points(self):
        self.assertEqual(distance_km(0,0,0,0),0)
        self.assertAlmostEqual(distance_km(0,0,0,1),111.195,places=2)
        self.assertAlmostEqual(distance_km(0,179,0,-179),222.39,places=1)

    def test_multi_supplier_combination_covers_gap(self):
        r=plan_recovery(self.item,self.suppliers,10,0,'balanced')
        best=r['plans'][0]
        self.assertEqual(best['missing'],0)
        self.assertEqual(len(best['shipments']),2)
        self.assertEqual(sum(s['quantity'] for s in best['shipments']),200)
        self.assertEqual(best['cost'],2260)
        self.assertAlmostEqual(best['carbon_kg'],.54,places=2)
        for p in r['plans']:
            supplied=100+sum(s['quantity'] for s in p['shipments'])
            self.assertAlmostEqual(supplied-sum(d['sold'] for d in p['days']),p['days'][-1]['stock'])

    def test_late_arrival_cannot_undo_earlier_lost_sales(self):
        s={**self.suppliers[0],'quantity':1000,'lead_days':8}
        r=plan_recovery(self.item,[s],10,0,'sales')
        self.assertEqual(r['plans'][0]['missing'],110)
        self.assertEqual(r['plans'][0]['shipments'][0]['quantity'],90)
        self.assertEqual(r['plans'][0]['first_shortage_day'],4)

    def test_stock_sufficient_means_no_procurement(self):
        r=plan_recovery({**self.item,'quantity':1000},self.suppliers,10,0,'balanced')
        self.assertEqual(len(r['plans']),1)
        self.assertEqual(r['plans'][0]['cost'],0)

    def test_horizon_and_demand_increase(self):
        r=plan_recovery(self.item,[{**s,'lead_days':11} for s in self.suppliers],10,30,'balanced')
        self.assertEqual(len(r['plans']),1)
        self.assertEqual(r['baseline']['missing'],290)
        self.assertEqual(r['eligible_suppliers'],0)

    def test_cost_priority_waits_but_exposes_loss(self):
        r=plan_recovery(self.item,self.suppliers,10,0,'cost')
        self.assertEqual(r['plans'][0]['id'],'wait')
        self.assertEqual(r['plans'][0]['revenue_at_risk'],20000)


class HTTPTests(unittest.TestCase):
    """Exercise real HTTP handlers without needing sandbox socket permissions."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=App(Path(self.tmp.name)/'test.db',secure_cookie=True)
        self.app.store.register(account('http@example.com'))

    def tearDown(self):self.tmp.cleanup()

    def request(self,method,path,body=None,cookie='',origin='http://localhost:5173',protect=True,raw=None):
        cls=make_handler(self.app)
        handler=object.__new__(cls)
        handler.command=method;handler.path=path;handler.request_version='HTTP/1.1';handler.requestline=method+' '+path+' HTTP/1.1'
        handler.client_address=('127.0.0.1',1234);handler.close_connection=True
        handler.headers=Message();handler.headers['Host']='localhost:5173'
        if origin:handler.headers['Origin']=origin
        if protect:handler.headers['X-Tarang-Request']='1'
        handler.headers['Content-Type']='application/json'
        if cookie:handler.headers['Cookie']=cookie
        payload=raw if raw is not None else json.dumps(body or {}).encode()
        handler.headers['Content-Length']=str(len(payload));handler.rfile=io.BytesIO(payload);handler.wfile=io.BytesIO()
        handler.log_request=lambda *a:None
        handler.handle_request()
        headers,content=handler.wfile.getvalue().split(b'\r\n\r\n',1)
        return headers.decode(),content

    def test_cookie_login_me_and_logout(self):
        h,b=self.request('POST','/api/login',dict(email='http@example.com',password='A-strong-test-password'))
        self.assertIn('200 OK',h);self.assertIn('HttpOnly',h);self.assertIn('SameSite=Lax',h);self.assertIn('Secure',h)
        cookie=next(line for line in h.splitlines() if line.startswith('Set-Cookie:')).split(': ',1)[1].split(';',1)[0]
        h,b=self.request('GET','/api/me',cookie=cookie)
        self.assertEqual(json.loads(b)['user']['email'],'http@example.com')
        self.request('POST','/api/logout',cookie=cookie)
        h,b=self.request('GET','/api/me',cookie=cookie)
        self.assertIn('401',h)

    def test_csrf_malformed_json_and_private_paths(self):
        for kwargs in [dict(origin='https://attacker.example'),dict(protect=False)]:
            h,b=self.request('POST','/api/login',**kwargs);self.assertIn('403',h)
        h,b=self.request('POST','/api/login',raw=b'broken');self.assertIn('400',h)
        for path in ['/data/test.db','/../server.py','/%2e%2e/server.py']:
            h,b=self.request('GET',path);self.assertIn('404',h)
        h,b=self.request('GET','/api/inventory');self.assertIn('401',h)
        h,b=self.request('GET','/');self.assertIn('200',h);self.assertIn(b'TARANG',b)

    def test_auth_throttle(self):
        for _ in range(30):self.app.limit_auth('test-client')
        with self.assertRaises(Error) as ctx:self.app.limit_auth('test-client')
        self.assertEqual(ctx.exception.status,429)


if __name__=='__main__':unittest.main()
